@echo off
echo ========================================
echo Verificando IP del ordenador...
echo ========================================
ipconfig | findstr /i "IPv4"
echo.
echo ========================================
echo Usa la IP que aparece en "Wi-Fi" o "Ethernet" 
echo cuando estes conectado al hotspot del telefono
echo ========================================
pause
