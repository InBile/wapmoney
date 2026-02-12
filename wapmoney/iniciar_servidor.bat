@echo off
echo ========================================
echo WAPMONEY - Iniciando servidor Flask
echo ========================================
echo.
echo Verificando IP del ordenador...
echo.
ipconfig | findstr /i "IPv4"
echo.
echo ========================================
echo IMPORTANTE: Usa la IP que aparece arriba
echo cuando estes conectado al hotspot del telefono
echo ========================================
echo.
echo Iniciando Flask en http://0.0.0.0:5000
echo.
echo Presiona Ctrl+C para detener el servidor
echo ========================================
echo.

cd /d "%~dp0"
if exist .venv\Scripts\activate.bat (
    call .venv\Scripts\activate.bat
)
python app.py

pause
