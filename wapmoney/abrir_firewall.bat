@echo off
echo Abriendo puerto 5000 en el firewall de Windows...
netsh advfirewall firewall add rule name="Flask WAPMONEY" dir=in action=allow protocol=TCP localport=5000
echo.
echo Si ves "Ok" arriba, el puerto esta abierto.
echo Si ves un error, ejecuta este archivo como Administrador (clic derecho - Ejecutar como administrador)
pause
