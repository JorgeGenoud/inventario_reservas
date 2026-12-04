---
id: SPEC-013
title: Bypass de Proxy (NO_PROXY), DNS Corporativo y HTTPS/TLS en Backend (Wheels)
status: IMPLEMENTED
updated_at: "2026-11-30"
related_adrs:
  - ADR-031
  - ADR-021
  - ADR-022
---

# SPEC-013 — Bypass de Proxy (`NO_PROXY`), DNS Corporativo y HTTPS/TLS en Backend

## 1. Alcance y Restricciones

- **Despliegue por *wheels*:** La configuración de red no puede depender de `sitecustomize.py` en `.venv` ni de permisos de Administrador para modificar variables de entorno de Windows (`Machine` / `User`).
- **Configurable sin recompilar:** Los hosts/DNS corporativos y las rutas de certificados TLS se definen en `.env` y se aplican al iniciar el proceso.

## 2. Contrato de Implementación

### 2.1 `backend/src/config/network_env.py`
- Constante `REQUIRED_NO_PROXY = ("127.0.0.1", "localhost", "::1")`.
- Función `configure_no_proxy(extra_hosts: Optional[Iterable[str] | str] = None) -> str`:
  - Lee entradas previas de `NO_PROXY` y `no_proxy` en `os.environ`.
  - Garantiza siempre los 3 hosts loopback (`127.0.0.1`, `localhost`, `::1`).
  - Fusiona `extra_hosts` (CSV o iterable), deduplicando de forma insensible a mayúsculas/minúsculas.
  - Escribe el resultado sincronizado en `os.environ["NO_PROXY"]` y `os.environ["no_proxy"]`.

### 2.2 Arranque en `backend/main.py`
1. Ejecuta `configure_no_proxy()` inmediatamente después de fijar `sys.path`, **antes** de importar `fastapi` o routers.
2. Tras importar `settings`, ejecuta `configure_no_proxy(settings.no_proxy)` para incorporar hosts/DNS corporativos declarados en `.env`.
3. Si `settings.ssl_cert_file` está definido, exporta `SSL_CERT_FILE` y `REQUESTS_CA_BUNDLE` a `os.environ` (`setdefault`).
4. En `if __name__ == "__main__"`:
   - Activa HTTPS en `uvicorn.run(...)` cuando `settings.ssl_certfile` y `settings.ssl_keyfile` están definidos (pasando `ssl_keyfile_password` si existe).
   - Fuerza `reload=False` cuando `settings.app_env.lower() == "production"`.

### 2.3 Contrato `.env` y `backend/src/config/settings.py`

| Variable `.env` | Atributo `Settings` | Valor por defecto | Propósito |
|---|---|---|---|
| `NO_PROXY` | `no_proxy` | `"127.0.0.1,localhost,::1"` | Hosts/DNS corporativos excluidos de proxy para el proceso Python (ej. `mapeo.corp.local,.corp.local`). |
| `HOST` | `host` | `"127.0.0.1"` | Interfaz de bind (`0.0.0.0` en producción). |
| `PORT` | `port` | `8000` | Puerto (`443` en producción HTTPS). |
| `RELOAD` | `reload` | `True` | Recarga en dev (desactivada automáticamente en `APP_ENV=production`). |
| `SSL_CERTFILE` | `ssl_certfile` | `None` | Ruta al certificado TLS PEM del servidor. |
| `SSL_KEYFILE` | `ssl_keyfile` | `None` | Ruta a la clave privada TLS PEM del servidor. |
| `SSL_KEYFILE_PASSWORD` | `ssl_keyfile_password` | `None` | Passphrase opcional de la clave privada. |
| `SSL_CERT_FILE` | `ssl_cert_file` | `None` | Ruta opcional al bundle PEM de la CA interna corporativa para llamadas salientes HTTPS. |

## 3. Comportamiento con DNS y HTTPS

- **Proceso Python (Servidor):** `NO_PROXY` evalúa solo el hostname (aplica por igual a `http://` y `https://`). Para que el backend excluya su propio DNS corporativo o dominios internos, deben agregarse en `NO_PROXY` dentro de `.env`. La validación de certificados en llamadas salientes HTTPS se controla aparte vía `SSL_CERT_FILE`.
- **Navegador (Cliente):** Ignora `NO_PROXY` del servidor y utiliza la configuración Proxy/PAC de Windows del equipo usuario. El certificado configurado en `SSL_CERTFILE` debe cubrir el DNS (`SAN`) y estar firmado por una CA confiable para el navegador.

## 4. Verificación y Manual Operativo

- **Tests unitarios:** `backend/tests/test_no_proxy_config.py` (**2/2 aprobados** offline, validando defaults loopback, merge de DNS corporativo, deduplicación y `urllib.request.proxy_bypass(...)`).
- **Manual operativo:** [docs/deploy/MANUAL_NOPROXY_DNS_HTTPS.md](../deploy/MANUAL_NOPROXY_DNS_HTTPS.md).
