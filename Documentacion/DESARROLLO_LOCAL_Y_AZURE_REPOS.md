# Desarrollo local y conexión con Azure Repos

**Actualizado:** 26/10/2026

## Qué debe estar en el clon

El clon en `C:\Users\RY45363\source\repos\App_Mapeo_Inventario_Reservas` ya contiene el código versionado necesario para empezar: `app.py`, módulos de `src\`, scripts de inicio y carpetas de soporte aprobadas. No copiar manualmente el código desde la carpeta de OneDrive.

No versionar en Git:

- Archivos de negocio de `01-Inventarios\` y `02-Agrupa Pozos\`; ya están en el checkout local y `.gitignore` los excluye.
- `.cache_mapa_inventario\`, que se puede regenerar.
- Credenciales, archivos de usuario o datasets que no hayan sido aprobados para versionado.

El `.venv\` dentro del clon es local y no debe publicarse. La raíz del repositorio es ahora la raíz de datos predeterminada; `MAPEO_DATA_DIR` o `-DataRoot` se reservan para un override explícito si en otra instalación los archivos están en otra ubicación.

El primer procesamiento lee los Excel directamente desde las carpetas del checkout. La aplicación guarda resultados derivados en `.cache_mapa_inventario`, excluida de Git. Las cachés se regeneran a partir de las fuentes locales.

## Verificar el clon y la rama

Abrir PowerShell en la carpeta del clon y ejecutar:

```powershell
Set-Location "C:\Users\RY45363\source\repos\App_Mapeo_Inventario_Reservas"
git status -sb
git branch --show-current
git remote -v
```

El estado esperado es la rama `feature/356065-revamping` siguiendo a `origin/feature/356065-revamping`, sin cambios pendientes. El remoto es el repositorio `App_Mapeo_Inventario_Reservas` del proyecto `Proyectos DataGMA`.

Actualizar la rama antes de trabajar:

```powershell
git fetch origin
git switch feature/356065-revamping
git pull --ff-only
```

Guardar cambios de forma selectiva y enviarlos a la rama de trabajo:

```powershell
git status --short
git add <archivos-de-codigo-o-documentacion>
git commit -m "Describe el cambio"
git push
```

No usar `git add .` hasta revisar que no se estén incluyendo datos locales. El `.gitignore` excluye `.venv`, datos de inventarios/pozos y caché; aun así, revisar `git status` antes de cada commit. No hacer commits en `main` ni en `backup/pre-revamping-2026-10-20`. El respaldo es una referencia de recuperación, no una rama de trabajo.

Git Credential Manager solicita la autenticación corporativa cuando sea necesaria. Azure CLI no es requisito para `clone`, `fetch`, `pull` o `push`. Nunca guardar un PAT, contraseña o token en el repositorio.

## Crear un `.venv` propio

### Antes de crear el entorno

Este equipo tiene Python 3.14.7, pero no Python 3.11. Además, todavía no existe un `requirements.txt` y no se confirmó qué versión de Python está aprobada ni qué versiones de paquetes requiere la aplicación.

Por eso, primero:

1. Confirmar con el equipo/soporte qué runtime Python se puede usar en YPF. Python 3.11 fue una opción considerada, pero no está instalado en este equipo.
2. Auditar imports y dependencias del código, incluyendo módulos con dependencias nativas.
3. Crear y validar un `requirements.txt` reproducible para ese runtime.

No instalar paquetes a ciegas ni reutilizar el `.venv` heredado. Si se aprueba y queda disponible Python 3.11, verificarlo con:

```powershell
py -3.11 --version
```

### Crear e instalar dependencias

Cuando la versión aprobada esté disponible y `requirements.txt` haya sido validado, desde la raíz del clon:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python --version
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Si la política de ejecución de PowerShell impide activar el entorno, no cambiarla globalmente: se puede invocar directamente el intérprete del entorno:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

El `.venv` está excluido por Git. No se debe copiar ni subir.

## Iniciar la aplicación

Una vez creado y probado el entorno, iniciar con la raíz del checkout como raíz de datos:

```powershell
.\iniciar_preliminar.ps1
```

El launcher también acepta `-DataRoot` para un override deliberado. Valida la carpeta, las dependencias críticas y la sintaxis de `app.py`, y luego inicia Streamlit en `http://127.0.0.1:8502`. También puede iniciarse directamente así:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8502
```

El launcher fija `--server.address 127.0.0.1`: durante la prueba local, la aplicación queda accesible solo desde esta computadora, no desde otros equipos de la red. Si faltan paquetes, no encuentra archivos o aparecen errores de datos, registrar el mensaje exacto antes de modificar código.

Para el piloto DuckDB + Parquet, una vez generados snapshots válidos, ejecutar `.\iniciar_piloto.ps1` en otra consola. El script usa una caché aislada y el puerto 8503; no cambia el backend ni la caché del proceso normal.

## Respaldo y recuperación

El respaldo de Azure Repos está en `backup/pre-revamping-2026-10-20`; la rama de desarrollo es `feature/356065-revamping`. Si se necesita restaurar el código, clonar la rama de respaldo en otra carpeta:

```powershell
git clone --branch backup/pre-revamping-2026-10-20 --single-branch `
  "https://dev.azure.com/Azure-DevOps-YPF-I/Proyectos%20DataGMA/_git/App_Mapeo_Inventario_Reservas"
```

Esto recupera el código y los soportes versionados, **no** los Excel excluidos, la caché ni el entorno virtual.
