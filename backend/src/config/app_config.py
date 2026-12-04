"""
Módulo de Configuración Global del Sistema (App_config).
Singleton en memoria con estructura definida 100% en código y persistencia
portable (MariaDB / SQL Server) como documento JSON en la tabla 'app_config'
mediante el puerto `IAppConfigRepositoryPort`.
"""
from __future__ import annotations

from datetime import datetime
import logging
import threading
import time
from typing import Any, Dict, Optional

from src.domain.ports.repository_port import IAppConfigRepositoryPort
from src.infrastructure.persistence.container import get_config_repository

logger = logging.getLogger(__name__)


class AppConfigSingleton:
    _instance: Optional["AppConfigSingleton"] = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._data: Dict[str, Any] = {
                        "q_actual": "Q3",
                        "anio_actual": datetime.now().year,
                    }
                    cls._instance._last_check: float = 0.0
                    cls._instance._repo_override: Optional[IAppConfigRepositoryPort] = None
        return cls._instance

    def _resolve_repo(self) -> IAppConfigRepositoryPort:
        return self._repo_override if self._repo_override is not None else get_config_repository()

    def cargar(self) -> None:
        """
        Carga el JSON desde el DBMS activo al arrancar el backend o al invocar `refresh()`.
        Si la base de datos falla o el JSON está corrupto, conserva los defaults
        definidos en código sin provocar la caída del servidor.
        """
        try:
            repo = self._resolve_repo()
            parsed = repo.get_config("App_config")
            if isinstance(parsed, dict):
                with self._lock:
                    self._data.update(parsed)
                    self._last_check = time.time()
                    logger.info("[App_config] Cargado exitosamente: %s", self._data)
            else:
                with self._lock:
                    snapshot = dict(self._data)
                self._guardar_en_db(snapshot)
                with self._lock:
                    self._last_check = time.time()
        except Exception as e:
            logger.warning("[App_config] Advertencia cargando desde BD: %s. Usando defaults en código.", e)

    def refresh(self) -> Dict[str, Any]:
        """Refresca explícitamente el estado en memoria desde BD (sin polling oculto en propiedades)."""
        self.cargar()
        with self._lock:
            return dict(self._data)

    @property
    def q_actual(self) -> str:
        """Acceso O(1) en memoria al trimestre actual (sin I/O SQL oculto)."""
        with self._lock:
            return str(self._data.get("q_actual", "Q3"))

    @property
    def anio_actual(self) -> int:
        """Acceso O(1) en memoria al año operativo actual (sin I/O SQL oculto)."""
        with self._lock:
            return int(self._data.get("anio_actual", datetime.now().year))

    def get(self, clave: str, default: Any = None) -> Any:
        """Acceso O(1) en memoria a cualquier propiedad de configuración."""
        with self._lock:
            return self._data.get(clave, default)

    def to_dict(self) -> Dict[str, Any]:
        """Retorna una copia del diccionario completo desde memoria."""
        with self._lock:
            return dict(self._data)

    def actualizar(self, cambios: Dict[str, Any]) -> Dict[str, Any]:
        """
        Actualiza el estado en memoria y persiste el JSON en el DBMS activo
        (MERGE WITH (HOLDLOCK) en SQL Server / ON DUPLICATE KEY UPDATE en MariaDB).
        Valida que 'q_actual' pertenezca a ('Q1', 'Q2', 'Q3', 'Q4').
        """
        if "q_actual" in cambios:
            val_q = str(cambios["q_actual"]).strip().upper()
            if val_q not in ("Q1", "Q2", "Q3", "Q4"):
                raise ValueError(f"Trimestre inválido '{val_q}'. Valores válidos: Q1, Q2, Q3, Q4.")
            cambios["q_actual"] = val_q

        if "anio_actual" in cambios:
            try:
                val_anio = int(cambios["anio_actual"])
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Año inválido '{cambios['anio_actual']}'.") from exc
            if val_anio < 2000 or val_anio > 2100:
                raise ValueError(f"Año fuera de rango '{val_anio}' (2000..2100).")
            cambios["anio_actual"] = val_anio

        with self._lock:
            self._data.update(cambios)
            self._guardar_en_db(self._data)
            self._last_check = time.time()
            return dict(self._data)

    def _guardar_en_db(self, datos: Dict[str, Any]) -> None:
        self._resolve_repo().save_config(datos, nombre="App_config")


# Instancia Singleton global consumida por toda la aplicación
App_config = AppConfigSingleton()
