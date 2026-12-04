"""ReadModel cacheado thread-safe para flags de enriquecimiento de inventario (PA y QA/QC)."""
from __future__ import annotations

import threading
from typing import Any, Callable, Dict, Optional, Set, Tuple

from cachetools import TTLCache


class InventoryEnrichmentCache:
    """Cachea sets de PA y mapas QA/QC por firma de release/marco para evitar recálculo por filtro.

    Se invalida de forma centralizada desde `MastersDependencyContainer.invalidate_db_cache()`.
    """

    def __init__(self, maxsize: int = 64, ttl: int = 300) -> None:
        self._pa_cache: TTLCache = TTLCache(maxsize=maxsize, ttl=ttl)
        self._qaqc_cache: TTLCache = TTLCache(maxsize=maxsize, ttl=ttl)
        self._lock = threading.RLock()

    def get_or_compute_pa_set(
        self,
        key: Tuple[Any, ...],
        compute_fn: Callable[[], Set[str]],
    ) -> Set[str]:
        with self._lock:
            if key in self._pa_cache:
                return self._pa_cache[key]
        result = compute_fn()
        with self._lock:
            self._pa_cache[key] = result
        return result

    def get_or_compute_qaqc_map(
        self,
        key: Tuple[Any, ...],
        compute_fn: Callable[[], Dict[str, str]],
    ) -> Dict[str, str]:
        with self._lock:
            if key in self._qaqc_cache:
                return self._qaqc_cache[key]
        result = compute_fn()
        with self._lock:
            self._qaqc_cache[key] = result
        return result

    def invalidate(self) -> None:
        with self._lock:
            self._pa_cache.clear()
            self._qaqc_cache.clear()
