"""Handlers polimórficos de ingesta por maestro (Open/Closed Principle)."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Protocol

from src.domain.entities.ingestion_job import IngestionJob
from src.domain.exceptions import ValidationFailedError

EmitFn = Callable[..., None]


@dataclass
class IngestionExecutionResult:
    """Resultado normalizado de un handler de ingesta."""

    records_loaded: int = 0
    release_ids: List[int] = field(default_factory=list)
    custom_result: Dict[str, Any] | None = None
    custom_message: str | None = None


class IMasterIngestionHandler(Protocol):
    """Contrato OCP para agregar nuevos maestros sin modificar `ProcessMasterIngestionUseCase`."""

    master_folder: str

    def handle(
        self,
        job: IngestionJob,
        staged: Path,
        file_sha: str,
        container: Any,
        emit: EmitFn,
    ) -> IngestionExecutionResult: ...


def _validate_structural_master(staged: Path, master_folder: str, filename: str) -> None:
    from src.domain.entities.validation_results import SourceMasterType
    from src.infrastructure.loaders.ingestion_validator_adapter import IngestionMasterFileValidatorAdapter

    v_map = {
        "01-Inventarios": SourceMasterType.INVENTARIOS,
        "02-Agrupa Pozos": SourceMasterType.AGRUPA_POZOS,
        "03-RES-REC": SourceMasterType.RES_REC,
    }
    target_type = v_map.get(master_folder)
    if target_type is None:
        return
    val_rep = IngestionMasterFileValidatorAdapter().validate_file(staged, target_type)
    if not val_rep.is_valid:
        err_msgs = [f"[{e.rule_code}] {e.message}" for e in val_rep.errors]
        raise ValidationFailedError(
            message=f"Validación estructural rechazada en '{filename}': {'; '.join(err_msgs)}",
            errors=err_msgs,
            warnings=[f"[{w.warning_code}] {w.message}" for w in val_rep.warnings],
            total_rows_read=val_rep.total_rows_read,
            accepted_rows_count=val_rep.accepted_rows_count,
            filename=filename,
        )


class InventoryIngestionHandler:
    master_folder = "01-Inventarios"

    def handle(
        self, job: IngestionJob, staged: Path, file_sha: str, container: Any, emit: EmitFn
    ) -> IngestionExecutionResult:
        from src.application.use_cases.load_inventory import _process_uploaded_excel_high_perf

        emit(
            job.job_id,
            status="PROCESSING",
            pct=40,
            stage="Parseando inventario y enriqueciendo",
            message="Ejecutando etapas de inventario y enriquecimiento Pivot...",
        )
        res = _process_uploaded_excel_high_perf(
            staged,
            job.filename,
            ejercicio_anio=job.ejercicio_anio or 2026,
            quarter_code=job.quarter_code or "Q3",
            marco_code=job.marco,
            require_db_persistence=True,
            as_draft=(job.draft == "TRUE"),
            upload_id=job.job_id,
        )

        # Extraer y persistir también las curvas reales de la hoja PozosTipo del mismo archivo de inventario
        pt_curves_loaded = 0
        try:
            curves = container.type_well_loader.load_type_well_curves(staged)
            if curves:
                from src.config.app_config import App_config

                rev_base = f"Upload_{Path(job.filename).stem}"[:42]
                rel_pt = container.release_repo.upsert_period_release(
                    domain_code="POZOS_TIPO",
                    marco_code="AMBOS",
                    ejercicio_anio=job.ejercicio_anio or 2026,
                    quarter_code=job.quarter_code or "Q3",
                    revision_label=f"{rev_base}_PT"[:50],
                    sha256_manifest=file_sha,
                    nombre_archivo=job.filename,
                    reference_year=App_config.anio_actual,
                    reference_quarter=App_config.q_actual,
                    as_draft=(job.draft == "TRUE"),
                )
                pt_curves_loaded = container.type_well_repo.save_type_well_curves(
                    rel_pt.release_id, curves, nombre_archivo=job.filename
                )
                res["pozos_tipo_curves_count"] = pt_curves_loaded
        except Exception:
            # No bloquear la ingesta principal de inventario si un archivo puntual carece de hoja PozosTipo válida
            pt_curves_loaded = 0

        extra_pt = f", {pt_curves_loaded} curvas Pozos Tipo" if pt_curves_loaded > 0 else ""
        return IngestionExecutionResult(
            records_loaded=int(res.get("wells_count", 0)),
            custom_result=res,
            custom_message=f"{job.filename} procesado ({res.get('wells_count', 0)} pozos{extra_pt}).",
        )


class PivotIngestionHandler:
    master_folder = "00-Archivos_Pivot"

    def handle(
        self, job: IngestionJob, staged: Path, file_sha: str, container: Any, emit: EmitFn
    ) -> IngestionExecutionResult:
        fname_up = job.filename.upper()
        hub_records = container.pivot_loader.load_hub_adr_lookup(staged) if ("GOR" not in fname_up and "POTI" not in fname_up) else []
        niveles = container.pivot_loader.load_nivel_equivalences(staged) if ("GOR" not in fname_up and "POTI" not in fname_up) else []
        pd_wells = container.pivot_loader.load_reference_pd_wells(staged) if ("GOR" not in fname_up and "POTI" not in fname_up) else []
        gor_records = container.pivot_loader.load_gor_poti_lookup(staged) if ("HUB" not in fname_up and "ADR" not in fname_up) else []

        count = 0
        if hub_records:
            count += container.pivot_repo.upsert_hub_adr_rules(hub_records)
        if niveles:
            count += container.pivot_repo.upsert_nivel_equivalences(niveles)
        if pd_wells:
            count += container.pivot_repo.upsert_reference_pd_wells(pd_wells)
        if gor_records:
            count += container.pivot_repo.upsert_gor_poti(gor_records)

        if count == 0:
            raise ValueError(
                f"No se pudieron extraer reglas Pivot válidas desde '{job.filename}' para persistir en base de datos."
            )
        return IngestionExecutionResult(records_loaded=count)


class AgrupaPozosIngestionHandler:
    master_folder = "02-Agrupa Pozos"

    def handle(
        self, job: IngestionJob, staged: Path, file_sha: str, container: Any, emit: EmitFn
    ) -> IngestionExecutionResult:
        _validate_structural_master(staged, self.master_folder, job.filename)
        curves = container.type_well_loader.load_type_well_curves(staged)
        trecs = container.tecnicos_loader.load_technical_volumes(staged, job.marco)
        if not curves and not trecs:
            raise ValueError(
                f"No se encontraron curvas de PozosTipo ni volúmenes técnicos en '{job.filename}'."
            )
        from src.config.app_config import App_config

        count = 0
        release_ids: List[int] = []
        rev_base = f"Upload_{Path(job.filename).stem}"[:42]
        if curves:
            rel_pt = container.release_repo.upsert_period_release(
                domain_code="POZOS_TIPO",
                marco_code="AMBOS",
                ejercicio_anio=job.ejercicio_anio,
                quarter_code=job.quarter_code,
                revision_label=f"{rev_base}_PT"[:50],
                sha256_manifest=file_sha,
                nombre_archivo=job.filename,
                reference_year=App_config.anio_actual,
                reference_quarter=App_config.q_actual,
                as_draft=(job.draft == "TRUE"),
            )
            count += container.type_well_repo.save_type_well_curves(
                rel_pt.release_id, curves, nombre_archivo=job.filename
            )
            release_ids.append(rel_pt.release_id)
        if trecs:
            rel_tec = container.release_repo.upsert_period_release(
                domain_code="TECNICOS",
                marco_code=job.marco,
                ejercicio_anio=job.ejercicio_anio,
                quarter_code=job.quarter_code,
                revision_label=f"{rev_base}_{job.marco}"[:50],
                sha256_manifest=file_sha,
                nombre_archivo=job.filename,
                reference_year=App_config.anio_actual,
                reference_quarter=App_config.q_actual,
                as_draft=(job.draft == "TRUE"),
            )
            count += container.tecnicos_repo.save_technical_volumes(
                rel_tec.release_id, trecs, nombre_archivo=job.filename
            )
            release_ids.append(rel_tec.release_id)
        return IngestionExecutionResult(records_loaded=count, release_ids=release_ids)


class ResRecIngestionHandler:
    master_folder = "03-RES-REC"

    def handle(
        self, job: IngestionJob, staged: Path, file_sha: str, container: Any, emit: EmitFn
    ) -> IngestionExecutionResult:
        _validate_structural_master(staged, self.master_folder, job.filename)
        rrecs = container.resrec_loader.load_resrec_balances(staged, job.marco)
        if not rrecs:
            raise ValueError(
                f"No se encontraron balances RES-REC válidos en '{job.filename}' ({job.marco})."
            )
        from src.config.app_config import App_config

        rel_rr = container.release_repo.upsert_period_release(
            domain_code="RESREC",
            marco_code=job.marco,
            ejercicio_anio=job.ejercicio_anio,
            quarter_code=job.quarter_code,
            revision_label=f"Upload_{Path(job.filename).stem}"[:50],
            sha256_manifest=file_sha,
            nombre_archivo=job.filename,
            reference_year=App_config.anio_actual,
            reference_quarter=App_config.q_actual,
            as_draft=(job.draft == "TRUE"),
        )
        count = container.resrec_repo.save_resrec_balances(rel_rr.release_id, rrecs)
        return IngestionExecutionResult(records_loaded=count, release_ids=[rel_rr.release_id])


class KmzIngestionHandler:
    master_folder = "04-Poligonos KMZ"

    def handle(
        self, job: IngestionJob, staged: Path, file_sha: str, container: Any, emit: EmitFn
    ) -> IngestionExecutionResult:
        pms = container.kmz_loader.load_kmz_geometries(staged)
        if not pms:
            raise ValueError(f"No se encontraron geometrías válidas en '{job.filename}'.")
        count = container.kmz_repo.save_kmz_layers(pms, nombre_archivo=job.filename)
        return IngestionExecutionResult(records_loaded=count)


class AnnualPlanIngestionHandler:
    master_folder = "05-PA"

    def handle(
        self, job: IngestionJob, staged: Path, file_sha: str, container: Any, emit: EmitFn
    ) -> IngestionExecutionResult:
        pa_wells = container.pa_loader.load_annual_plan(staged)
        if not pa_wells:
            raise ValueError(
                f"No se encontraron pozos de Plan Anual válidos (hoja PA) en '{job.filename}'."
            )
        count = container.pa_repo.save_annual_plan(pa_wells, nombre_archivo=job.filename)
        return IngestionExecutionResult(records_loaded=count)


def build_default_ingestion_handlers() -> Dict[str, IMasterIngestionHandler]:
    """Construye el registro por defecto de handlers de ingesta (extensible por OCP)."""
    handlers: List[IMasterIngestionHandler] = [
        InventoryIngestionHandler(),
        PivotIngestionHandler(),
        AgrupaPozosIngestionHandler(),
        ResRecIngestionHandler(),
        KmzIngestionHandler(),
        AnnualPlanIngestionHandler(),
    ]
    return {h.master_folder: h for h in handlers}
