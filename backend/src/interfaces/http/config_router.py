"""
Router de API para el Objeto de Configuración Global (App_config).
Provee lectura directa desde memoria y mutación con persistencia JSON.
"""

from typing import Any, Dict
from fastapi import APIRouter, Body, HTTPException
from src.bootstrap.container import get_container
from src.application.use_cases.quarter_rollover import RolloverActualQuarterUseCase
from src.config.app_config import App_config
from src.infrastructure.persistence.sqlalchemy_uow import SqlAlchemyUnitOfWork

router = APIRouter(prefix="/config", tags=["config"])

@router.get("", summary="Obtener configuración global actual")
def get_config() -> Dict[str, Any]:
    """Retorna el documento de configuración completo desde el Singleton en memoria."""
    return App_config.to_dict()

@router.patch("", summary="Actualizar propiedades de configuración")
def update_config(payload: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
    """
    Actualiza una o varias propiedades en App_config y persiste el JSON en MariaDB.
    Ejemplo:
      {"q_actual": "Q4"}
    """
    if not isinstance(payload, dict) or not payload:
        raise HTTPException(status_code=400, detail="El cuerpo debe ser un objeto JSON con las claves a actualizar.")

    try:
        nuevo_estado = App_config.actualizar(payload)
        get_container().invalidate_db_cache()
        return {
            "status": "ok",
            "mensaje": "Configuración actualizada correctamente",
            "config": nuevo_estado
        }
    except ValueError as val_err:
        raise HTTPException(status_code=422, detail=str(val_err))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Error actualizando configuración: {exc}")


@router.post("/rollover-quarter", summary="Ejecutar rollover trimestral irreversible (q_actual + ACTUAL->HISTORICO + DRAFT->ACTUAL)")
def rollover_quarter(payload: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
    """
    Ejecuta de forma atómica el cambio de q_actual:
      1. Todos los lotes ACTUAL periódicos pasan a HISTORICO.
      2. Todos los lotes DRAFT periódicos pasan a ACTUAL.
      3. Se persiste el nuevo q_actual en App_config.
    """
    if not isinstance(payload, dict) or "q_actual" not in payload:
        raise HTTPException(status_code=400, detail="El cuerpo debe incluir 'q_actual'.")

    target_quarter = str(payload.get("q_actual") or "")
    actor_user = str(payload.get("actor_user") or "ui_user")

    try:
        def _after_commit() -> None:
            get_container().invalidate_db_cache()
            App_config.refresh()

        use_case = RolloverActualQuarterUseCase(
            config_store=App_config,
            uow=SqlAlchemyUnitOfWork(),
            on_committed=_after_commit,
        )
        return use_case.execute(target_quarter=target_quarter, actor_user=actor_user)
    except ValueError as val_err:
        raise HTTPException(status_code=422, detail=str(val_err))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Error ejecutando rollover trimestral: {exc}")
