"""Decorator de caché thread-safe sobre MasterReleaseRepository (Hexagonal + SRP/OCP/LSP)."""
from __future__ import annotations

import threading
from typing import Any, Callable, Optional, Tuple

from cachetools import TTLCache


class CachedMasterReleaseRepository:
    """Envuelve un MasterReleaseRepository cacheando lecturas de catálogo/releases.

    - Respeta LSP: expone exactamente la misma interfaz que el repositorio envuelto.
    - Cumple SRP/OCP: aísla la política de caché TTL fuera del repositorio SQL y del container.
    - Cualquier mutación (creación, activación, promoción, rollover, borrado) invalida el caché.
    """

    _READ_METHODS = frozenset(
        {
            "get_release",
            "get_active_release",
            "list_releases",
            "resolve_effective_releases",
            "list_historical_tree",
            "list_draft_summary",
            "find_by_sha256",
        }
    )

    def __init__(self, inner: Any, maxsize: int = 256, ttl: int = 120) -> None:
        self._inner = inner
        self._cache: TTLCache = TTLCache(maxsize=maxsize, ttl=ttl)
        self._lock = threading.RLock()

    @property
    def __class__(self) -> type:  # type: ignore[override]
        """Preserva compatibilidad con isinstance(...) respecto al repositorio envuelto (LSP)."""
        return self._inner.__class__

    def invalidate(self) -> None:
        """Limpia todas las entradas cacheadas de releases."""
        with self._lock:
            self._cache.clear()

    @staticmethod
    def _make_key(method_name: str, args: Tuple[Any, ...], kwargs: dict[str, Any]) -> Tuple[Any, ...]:
        def _freeze(val: Any) -> Any:
            if isinstance(val, list):
                return tuple(_freeze(x) for x in val)
            if isinstance(val, dict):
                return tuple(sorted((k, _freeze(v)) for k, v in val.items()))
            if isinstance(val, set):
                return frozenset(_freeze(x) for x in val)
            return val

        frozen_args = tuple(_freeze(a) for a in args)
        frozen_kwargs = tuple(sorted((k, _freeze(v)) for k, v in kwargs.items()))
        return (method_name, frozen_args, frozen_kwargs)

    def _cached_call(self, method_name: str, fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        key = self._make_key(method_name, args, kwargs)
        with self._lock:
            if key in self._cache:
                return self._cache[key]
        result = fn(*args, **kwargs)
        with self._lock:
            self._cache[key] = result
        return result

    def __getattr__(self, name: str) -> Any:
        attr = getattr(self._inner, name)
        if not callable(attr):
            return attr
        if name in self._READ_METHODS:
            def _read_wrapper(*args: Any, **kwargs: Any) -> Any:
                return self._cached_call(name, attr, *args, **kwargs)

            return _read_wrapper

        # Cualquier otro método invocable (escrituras/promociones/rollover) invalida el caché
        def _write_wrapper(*args: Any, **kwargs: Any) -> Any:
            try:
                return attr(*args, **kwargs)
            finally:
                self.invalidate()

        return _write_wrapper
