# ADR-031 — Bypass de Proxy (`NO_PROXY`) en Proceso Python y Configuración TLS/HTTPS Compatible con Wheels

- **Estado:** `ACCEPTED / IMPLEMENTED` — Actualizado: `2026-11-30`
- **Previene:** envío accidental de tráfico local (`127.0.0.1`, `localhost`, `::1`) o de DNS interno hacia el proxy corporativo desde el proceso Python; dependencia de variables de entorno de Windows (`Machine`/`User`), `sitecustomize.py` o permisos de Administrador incompatibles con despliegue mediante *wheels*; necesidad de recompilar el *wheel* cuando cambia el DNS corporativo o la ruta del certificado TLS.

## Contexto

En entornos corporativos Windows donde el backend FastAPI/Uvicorn se distribuye como paquete Python (*wheel*) y se ejecuta sin permisos de Administrador sobre el sistema operativo:

1. No es viable depender de variables de entorno globales de Windows (`Machine` o `User`) ni de modificar `sitecustomize.py` dentro de un `.venv`.
2. Las librerías HTTP de Python (`urllib`, `requests`, `httpx`) leen `NO_PROXY` / `no_proxy` desde `os.environ` (y en Windows `urllib.request.proxy_bypass` evalúa primero el entorno y luego el registro de Internet Options).
3. Al publicar el servicio bajo un **DNS corporativo con HTTPS**, se requiere configurar certificados TLS (`SSL_CERTFILE`/`SSL_KEYFILE`) y, opcionalmente, una CA interna corporativa (`SSL_CERT_FILE`) exclusivamente vía `.env`, sin tocar código ni reconstruir el *wheel*.

## Decisión

1. **Módulo aislado sin dependencias externas (`backend/src/config/network_env.py`):**
   - Implementa `configure_no_proxy(extra_hosts)` que garantiza siempre `127.0.0.1`, `localhost` y `::1`, preserva entradas previas, deduplica sin distinguir mayúsculas/minúsculas y sincroniza `os.environ["NO_PROXY"]` y `os.environ["no_proxy"]`.
2. **Inyección temprana + extensión vía `.env` (`backend/main.py` y `backend/src/config/settings.py`):**
   - `backend/main.py` ejecuta `configure_no_proxy()` al inicio absoluto, **antes** de importar FastAPI o routers.
   - Al cargar `settings` desde `.env`, vuelve a invocar `configure_no_proxy(settings.no_proxy)` para fusionar hosts/DNS corporativos adicionales (ej. `mapeo.tu-empresa.corp,.tu-empresa.corp`).
3. **Soporte nativo TLS/HTTPS en Uvicorn vía `.env`:**
   - `Settings` expone `ssl_certfile`, `ssl_keyfile`, `ssl_keyfile_password` y `ssl_cert_file` (CA interna opcional).
   - Si `ssl_cert_file` está definido en `.env`, `backend/main.py` exporta `SSL_CERT_FILE` y `REQUESTS_CA_BUNDLE` a `os.environ` para llamadas salientes HTTPS del proceso Python.
   - En `if __name__ == "__main__"`, `uvicorn.run(...)` activa HTTPS cuando `ssl_certfile` y `ssl_keyfile` están configurados y desactiva `reload` automáticamente cuando `APP_ENV=production`.
4. **Frontera explícita Servidor vs. Navegador:**
   - `NO_PROXY` en el proceso Python gobierna únicamente el tráfico saliente del backend; el navegador del usuario siempre decide su ruteo según la configuración Proxy/PAC de Windows en el equipo cliente.

## Consecuencias

- **Pro:** 100 % autocontenido dentro del *wheel*; cero dependencia de permisos de Administrador en Windows o `sitecustomize.py`; agregar un DNS corporativo o rotar certificados TLS requiere solo editar `.env` y reiniciar el servicio; verificable offline mediante tests unitarios sin drivers de BD (`test_no_proxy_config.py`).
- **Con:** No controla el comportamiento de proxy del navegador del usuario (limitación de seguridad propia de los navegadores); los certificados TLS deben estar en formato PEM y ser emitidos por una CA confiable para el navegador corporativo.

## Trazabilidad en Código y Documentación

- `backend/src/config/network_env.py` (`configure_no_proxy`, `REQUIRED_NO_PROXY`)
- `backend/src/config/settings.py` (`no_proxy`, `ssl_certfile`, `ssl_keyfile`, `ssl_keyfile_password`, `ssl_cert_file`)
- `backend/main.py` (inyección temprana de `NO_PROXY`, exportación de CA bundle y arranque TLS en `uvicorn.run`)
- `.env` (sección *Red, Proxy Bypass (`NO_PROXY`), DNS y HTTPS / TLS*)
- `backend/tests/test_no_proxy_config.py` (2/2 tests aprobados)
- [SPEC-013](../specs/SPEC-013-noproxy-dns-y-https-backend.md) y [MANUAL_NOPROXY_DNS_HTTPS.md](../deploy/MANUAL_NOPROXY_DNS_HTTPS.md)
