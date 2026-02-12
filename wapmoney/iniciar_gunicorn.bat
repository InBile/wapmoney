@echo off
REM Script para iniciar WAPMoney con Gunicorn en Windows
REM Requiere: pip install gunicorn

REM Verificar si está en el directorio correcto
if not exist app.py (
    echo Error: app.py no encontrado. Ejecutar desde la raiz del proyecto.
    pause
    exit /b 1
)

echo.
echo ============================================
echo  INICIANDO WAPMONEY CON GUNICORN
echo ============================================
echo.

REM Verificar si virtual environment existe
if exist venv\ (
    call venv\Scripts\activate.bat
    echo ✓ Virtual environment activado
) else (
    echo ⚠ Virtual environment no encontrado
    echo   Ejecutar: python -m venv venv
    echo   Luego: venv\Scripts\activate.bat
    echo   Luego: pip install -r requirements.txt
)

REM Crear database si no existe
if not exist instance\ (
    mkdir instance
    echo ✓ Carpeta instance creada
)

echo.
echo Iniciando Gunicorn con configuración de optimización...
echo Configuración:
echo   - Workers: 17 (puede ajustar según CPU cores)
echo   - Threads por worker: 4
echo   - Timeout: 60 segundos
echo   - Port: 5000
echo.
echo Acceso en: http://localhost:5000
echo.

REM Ejecutar Gunicorn
gunicorn -c gunicorn_config.py "app:create_app()" --bind 0.0.0.0:5000

pause
