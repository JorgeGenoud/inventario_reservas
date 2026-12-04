"""Domain Ports & Value Objects for Database Connection Strategies (Hexagonal + SOLID).

Zero dependencies on Pydantic, FastAPI, or SQLAlchemy drivers.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Mapping, Optional, Protocol, Union


@dataclass(frozen=True)
class DatabasePassword:
    """Immutable Value Object que encapsula cualquier contraseña de base de datos.

    - Protege contra fugas accidentales en logs/tracebacks (`__str__` y `__repr__` enmascarados).
    - Preserva el valor exacto sin alteraciones destructivas.
    - Provee escape estándar ODBC para escenarios `odbc_connect`.
    """

    _value: str = field(repr=False)

    def __post_init__(self) -> None:
        if not isinstance(self._value, str):
            raise TypeError(f"DatabasePassword requiere str, recibido {type(self._value).__name__}")

    @classmethod
    def from_raw(cls, raw: Union[str, "DatabasePassword", None]) -> "DatabasePassword":
        if isinstance(raw, cls):
            return raw
        if raw is None:
            return cls("")
        return cls(str(raw))

    def reveal(self) -> str:
        """Retorna el secreto en texto plano exclusivamente para el adaptador de conexión."""
        return self._value

    def is_empty(self) -> bool:
        return len(self._value) == 0

    def odbc_escaped(self) -> str:
        """Escapa el valor según la especificación de cadenas de conexión ODBC (`{...}`)."""
        val = self._value
        if any(ch in val for ch in (";", "{", "}")) or val != val.strip():
            return "{" + val.replace("}", "}}") + "}"
        return val

    def __str__(self) -> str:
        return "***"

    def __repr__(self) -> str:
        return "DatabasePassword(***)"


@dataclass(frozen=True)
class ConnectionSpec:
    """Especificación agnóstica de framework para construir una URL de conexión a BD."""

    drivername: str
    username: Optional[str] = None
    password: Optional[DatabasePassword] = None
    host: Optional[str] = None
    port: Optional[int] = None
    database: Optional[str] = None
    query: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class DatabaseCredentials:
    """Immutable Value Object holding resolved connection parameters."""

    host: str
    port: int
    database: str
    user: str
    password: Union[DatabasePassword, str] = field(repr=False)
    driver: str = "ODBC Driver 18 for SQL Server"
    trusted_connection: bool = False
    encrypt: bool = True
    trust_server_certificate: bool = True
    application_name: str = "MapeoInventarioAPI"

    def __post_init__(self) -> None:
        object.__setattr__(self, "password", DatabasePassword.from_raw(self.password))

    @property
    def secret_password(self) -> DatabasePassword:
        """Acceso tipado al Value Object `DatabasePassword`."""
        return DatabasePassword.from_raw(self.password)


class IDatabaseUrlBuilder(Protocol):
    """Puerto reutilizable para construir URLs de conexión seguras para cualquier BD/password (ISP + DIP)."""

    def build(self, spec: ConnectionSpec) -> Any:
        ...

    def render(self, spec: ConnectionSpec, *, hide_password: bool = False) -> str:
        ...

    def build_odbc_connect(
        self,
        drivername: str,
        odbc_params: Mapping[str, str],
        password: Optional[DatabasePassword] = None,
        *,
        password_key: str = "PWD",
    ) -> Any:
        ...


class IDatabaseDialectStrategy(Protocol):
    """Port for DBMS-specific URL and engine configuration (ISP + DIP + OCP)."""

    @property
    def dialect_name(self) -> str:
        ...

    def build_sync_url_object(self, creds: DatabaseCredentials) -> Any:
        ...

    def build_async_url_object(self, creds: DatabaseCredentials) -> Any:
        ...

    def build_sync_url(self, creds: DatabaseCredentials) -> str:
        ...

    def build_async_url(self, creds: DatabaseCredentials) -> str:
        ...

    def engine_kwargs(self, echo: bool = False) -> Dict[str, Any]:
        ...


class ISchemaProvisionerPort(Protocol):
    """Puerto para provisión e inspección de esquema DDL (ISP + DIP)."""

    def test_connection(self) -> None:
        ...

    def expected_tables(self) -> List[str]:
        ...

    def create_schema(self) -> List[str]:
        ...

    def inspect_existing_tables(self) -> List[str]:
        ...
