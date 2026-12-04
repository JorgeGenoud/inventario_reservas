"""Caso de uso de Aplicación: Rollover Trimestral Irreversible (Hexagonal + SOLID + UoW ACID).

Responsabilidad Única (SRP):
  1. Validar el trimestre destino (Q1..Q4) y evitar rollovers redundantes al mismo Q vigente.
  2. Ejecutar dentro de una única transacción ACID (`IUnitOfWork`):
     - ACTUAL -> HISTORICO (para todos los dominios periódicos)
     - DRAFT  -> ACTUAL    (para los dominios periódicos con borrador)
     - Persistencia de `q_actual` y `anio_actual` en `app_config`
  3. Solo después del `commit()` exitoso, refrescar `App_config` en RAM e invocar `on_committed()`.
"""
from __future__ import annotations

from typing import Any, Callable, Dict, Optional, Protocol, Tuple

from src.domain.entities.masters import VALID_DOMAIN_CODES, current_calendar_year
from src.domain.ports.master_repositories import IReleaseRepositoryPort
from src.domain.ports.unit_of_work import IUnitOfWork

VALID_QUARTERS: Tuple[str, ...] = ("Q1", "Q2", "Q3", "Q4")


class IAppConfigStore(Protocol):
    """Puerto mínimo de configuración global (ISP + DIP)."""

    @property
    def q_actual(self) -> str:
        ...

    def actualizar(self, cambios: Dict[str, Any]) -> Dict[str, Any]:
        ...


class RolloverActualQuarterUseCase:
    """Orquesta el cambio irreversible de q_actual y la promoción DRAFT -> ACTUAL."""

    def __init__(
        self,
        config_store: IAppConfigStore,
        release_repo: Optional[IReleaseRepositoryPort] = None,
        periodic_domains: Tuple[str, ...] = VALID_DOMAIN_CODES,
        uow: Optional[IUnitOfWork] = None,
        on_committed: Optional[Callable[[], None]] = None,
    ) -> None:
        self._config_store = config_store
        self._release_repo = release_repo
        self._periodic_domains = periodic_domains
        self._uow = uow
        self._on_committed = on_committed

    def execute(self, target_quarter: str, actor_user: str = "ui_user") -> Dict[str, Any]:
        q_target = str(target_quarter or "").strip().upper()
        if q_target not in VALID_QUARTERS:
            raise ValueError(
                f"Trimestre inválido '{q_target}'. Valores permitidos: {', '.join(VALID_QUARTERS)}."
            )

        q_previous = str(self._config_store.q_actual or "").strip().upper()
        if q_target == q_previous:
            raise ValueError(
                f"El trimestre seleccionado ({q_target}) ya es el q_actual vigente."
            )

        anio_prev = int(getattr(self._config_store, "anio_actual", None) or current_calendar_year())
        anio_next = anio_prev + 1 if (q_previous == "Q4" and q_target == "Q1") else anio_prev
        actor = (actor_user or "ui_user").strip() or "ui_user"

        if self._uow is not None:
            base_cfg = self._config_store.to_dict() if hasattr(self._config_store, "to_dict") else {}
            nuevo_config = {**base_cfg, "q_actual": q_target, "anio_actual": anio_next}
            with self._uow:
                rollover_stats = self._uow.releases.rollover_drafts_to_actual(
                    periodic_domains=self._periodic_domains,
                    actor_user=actor,
                )
                self._uow.config.save_config(nuevo_config, nombre="App_config")
                self._uow.commit()

            # Post-commit: refrescar singleton en RAM e invalidar cachés
            if hasattr(self._config_store, "refresh"):
                nuevo_config = self._config_store.refresh()
        else:
            if self._release_repo is None:
                raise RuntimeError("Se requiere `uow` o `release_repo` para ejecutar el rollover trimestral.")
            rollover_stats = self._release_repo.rollover_drafts_to_actual(
                periodic_domains=self._periodic_domains,
                actor_user=actor,
            )
            nuevo_config = self._config_store.actualizar({"q_actual": q_target, "anio_actual": anio_next})

        if self._on_committed is not None:
            self._on_committed()

        return {
            "status": "ok",
            "q_previous": q_previous,
            "q_actual": q_target,
            "anio_previous": anio_prev,
            "anio_actual": anio_next,
            "demoted_actual_count": int(rollover_stats.get("demoted_actual_count", 0)),
            "promoted_draft_count": int(rollover_stats.get("promoted_draft_count", 0)),
            "promoted_releases": rollover_stats.get("promoted_releases", []),
            "config": nuevo_config,
        }
