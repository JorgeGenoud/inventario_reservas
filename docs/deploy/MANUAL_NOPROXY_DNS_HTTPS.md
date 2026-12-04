# Manual de Configuración: `NO_PROXY`, DNS Corporativo y HTTPS

Este manual explica cómo está implementado el bypass de proxy (`NO_PROXY`) en **Mapeo de Inventario Reservas** (compatible con despliegue por *wheels* sin permisos de Administrador en Windows) y cómo configurar la aplicación cuando se publica bajo un **DNS corporativo con HTTPS**.

---

## 1. Cómo funciona `NO_PROXY` en el Backend

La aplicación configura `NO_PROXY` y `no_proxy` directamente en el proceso Python al arrancar, sin depender de variables de entorno globales de Windows ni de `sitecustomize.py`:

1. **[backend/src/config/network_env.py](../../backend/src/config/network_env.py):** expone `configure_no_proxy(extra_hosts)` que:
   - Garantiza siempre los hosts locales: `127.0.0.1`, `localhost`, `::1`.
   - Preserva cualquier valor previo de `NO_PROXY` / `no_proxy`.
   - Fusiona hosts adicionales (sin duplicados, insensible a mayúsculas/minúsculas).
   - Sincroniza `os.environ["NO_PROXY"]` y `os.environ["no_proxy"]`.
2. **[backend/main.py](../../backend/main.py):**
   - Ejecuta `configure_no_proxy()` al inicio absoluto, **antes** de importar FastAPI o librerías de red.
   - Al cargar `settings` desde `.env`, vuelve a ejecutar `configure_no_proxy(settings.no_proxy)` para sumar los DNS/IPs configurados por entorno **sin recompilar el wheel**.
   - Si se define `SSL_CERT_FILE` en `.env`, exporta `SSL_CERT_FILE` y `REQUESTS_CA_BUNDLE` a `os.environ` para que Python confíe en la CA corporativa en llamadas salientes HTTPS.
3. **[backend/src/config/settings.py](../../backend/src/config/settings.py):** lee las variables de red y TLS desde `.env` (`.env` en `backend/` o en la raíz del proyecto).

---

## 2. Referencia de variables en `.env`

| Variable | Ejemplo Dev | Ejemplo Producción (DNS + HTTPS) | Descripción |
|---|---|---|---|
| `NO_PROXY` | `127.0.0.1,localhost,::1` | `127.0.0.1,localhost,::1,mapeo.tu-empresa.corp,.tu-empresa.corp` | Lista separada por comas de hosts/dominios que Python alcanza sin pasar por proxy. El prefijo `.dominio.corp` cubre todos sus subdominios. |
| `HOST` | `127.0.0.1` | `0.0.0.0` | Interfaz de red donde escucha Uvicorn. `0.0.0.0` acepta tráfico desde la red/DNS. |
| `PORT` | `8000` | `443` | Puerto de escucha (`443` para HTTPS estándar). |
| `APP_ENV` | `development` | `production` | En `production`, `backend/main.py` desactiva `reload` automáticamente. |
| `RELOAD` | `true` | `false` | Recarga automática (solo desarrollo). |
| `SSL_CERTFILE` | *(comentado)* | `C:/certs/mapeo.tu-empresa.corp.crt` | Ruta al certificado TLS del servidor en formato PEM (emitido por CA corporativa para el DNS). |
| `SSL_KEYFILE` | *(comentado)* | `C:/certs/mapeo.tu-empresa.corp.key` | Ruta a la clave privada TLS en formato PEM. |
| `SSL_KEYFILE_PASSWORD` | *(comentado)* | *(vacío o passphrase)* | Contraseña de la clave privada si está encriptada. |
| `SSL_CERT_FILE` | *(comentado)* | `C:/certs/corp-root-ca.pem` | *(Opcional)* Certificado raíz de la CA corporativa si Python hace requests salientes `https://` a servicios internos. |
| `CORS_ORIGINS` | `["http://localhost:5174",...]` | `["https://mapeo.tu-empresa.corp"]` | Orígenes permitidos cuando el frontend y el backend no comparten el mismo origen. |

---

## 3. Escenarios de Configuración

### Escenario A — Desarrollo Local (HTTP)

Configuración por defecto en [.env](../../.env):

```dotenv
APP_ENV=development
HOST=127.0.0.1
PORT=8000
RELOAD=true
NO_PROXY=127.0.0.1,localhost,::1
# SSL_CERTFILE=
# SSL_KEYFILE=
```

### Escenario B — Producción con DNS Corporativo y HTTPS

1. Obtener del equipo de Infraestructura/Seguridad el certificado TLS para el DNS (ej. `mapeo.tu-empresa.corp`) en formato **PEM** (`cert` + `key`).
2. Configurar el `.env` de producción (sin recompilar el wheel):

```dotenv
APP_ENV=production
LOG_LEVEL=INFO
HOST=0.0.0.0
PORT=443
RELOAD=false

NO_PROXY=127.0.0.1,localhost,::1,mapeo.tu-empresa.corp,.tu-empresa.corp
CORS_ORIGINS=["https://mapeo.tu-empresa.corp"]

SSL_CERTFILE=C:/certs/mapeo.tu-empresa.corp.crt
SSL_KEYFILE=C:/certs/mapeo.tu-empresa.corp.key
# SSL_KEYFILE_PASSWORD=

# Opcional: solo si Python realiza llamadas HTTPS salientes a servicios internos con CA corporativa
# SSL_CERT_FILE=C:/certs/corp-root-ca.pem
```

3. Arrancar el servidor (vía `python backend/main.py` o `uvicorn` con los flags equivalentes):

```powershell
# Opción 1: usando backend/main.py (lee HOST, PORT, SSL_CERTFILE, SSL_KEYFILE desde .env)
python backend/main.py

# Opción 2: invocando uvicorn directo (ej. en Servicio Windows)
uvicorn main:app --app-dir backend --host 0.0.0.0 --port 443 --workers 1 --ssl-certfile C:/certs/mapeo.tu-empresa.corp.crt --ssl-keyfile C:/certs/mapeo.tu-empresa.corp.key
```

> **Importante:** Mantener `--workers 1` mientras el repositorio de jobs asíncronos (`_JOB_REPO`) y el bus de progreso (`_PROGRESS_BUS`) residan en memoria del proceso.

---

## 4. Qué sucede al usar DNS y HTTPS (Servidor vs. Navegador)

Es fundamental distinguir quién decide si usa proxy y quién valida el certificado:

### En el Servidor (Proceso Python)
- **`NO_PROXY` aplica igual a HTTP y HTTPS:** evalúa únicamente el **hostname** (sin esquema ni puerto).
- **`127.0.0.1,localhost,::1` no cubre tu DNS:** si Python invoca `https://mapeo.tu-empresa.corp`, ese hostname debe figurar en `NO_PROXY` dentro del `.env`.
- **Validación TLS saliente:** `NO_PROXY` no desactiva la verificación de certificados. Si Python llama a un servicio interno con CA privada, configurar `SSL_CERT_FILE` en `.env`.

### En el Navegador del Usuario (`https://mapeo.tu-empresa.corp`)
- **El navegador NO lee el `NO_PROXY` del servidor:** usa las reglas de Proxy/PAC configuradas en Windows en la PC del usuario.
  - Si el DNS está en zona de intranet / bypass del PAC → conexión **directa** por HTTPS.
  - Si el DNS **no** tiene bypass en el PAC → el navegador abre un túnel `HTTP CONNECT` hacia `:443` a través del proxy corporativo.
- **Certificado TLS:** en ambos casos, el certificado configurado en `SSL_CERTFILE` debe coincidir con el DNS (`CN` / `SAN`) y estar emitido por una CA confiable para el navegador corporativo (no autofirmado).

---

## 5. Verificación Rápida

### 1. Probar bypass de `NO_PROXY` en Python
```powershell
python -c "import sys, urllib.request; sys.path.insert(0, 'backend'); from src.config.network_env import configure_no_proxy; configure_no_proxy('mapeo.tu-empresa.corp,.tu-empresa.corp'); print('127.0.0.1:', urllib.request.proxy_bypass('127.0.0.1')); print('DNS:', urllib.request.proxy_bypass('mapeo.tu-empresa.corp'))"
```
Resultado esperado: `True` para ambos.

### 2. Ejecutar tests unitarios de `NO_PROXY`
```powershell
python -m pytest backend/tests/test_no_proxy_config.py -v
```

### 3. Verificar puerto `443` libre en el servidor Windows
```powershell
netstat -ano | findstr ":443"
```

---

## 6. Diagnóstico de Problemas Frecuentes

| Síntoma | Causa probable | Solución |
|---|---|---|
| `urllib.request.proxy_bypass('mi-dns')` devuelve `False` | El DNS no está en `NO_PROXY` del `.env` | Agregar `mi-dns` o `.dominio.corp` a `NO_PROXY` en `.env` y reiniciar el servicio. |
| `SSL: CERTIFICATE_VERIFY_FAILED` en llamadas salientes de Python | Certificado emitido por CA privada no incluida en `certifi` | Configurar `SSL_CERT_FILE=C:/ruta/corp-root-ca.pem` en `.env`. |
| El navegador muestra advertencia de certificado no seguro | Certificado autofirmado o el DNS no coincide con el `SAN` del certificado | Solicitar certificado emitido por la CA corporativa que incluya el DNS exacto en `SAN`. |
| Uvicorn no puede abrir el puerto `443` (`PermissionError` / `Address already in use`) | IIS, `HTTP.sys` o WinRM ya ocupan `:443`, o la cuenta no tiene permiso | Revisar con `netstat -ano \| findstr ":443"` y liberar el puerto o usar el puerto autorizado por IT. |
| Error de CORS desde `https://mapeo.tu-empresa.corp` | Origen HTTPS no listado en `CORS_ORIGINS` (cuando front y back no comparten origen) | Agregar `"https://mapeo.tu-empresa.corp"` a `CORS_ORIGINS` en `.env`. |
