#!/usr/bin/env python
"""Script para verificar que Flask está accesible desde la red local."""
import socket
import subprocess

def get_local_ip():
    """Obtiene la IP local del ordenador."""
    try:
        # Conecta a un servidor externo para obtener la IP local
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return None

def check_port_open(ip, port):
    """Verifica si un puerto está abierto."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        result = sock.connect_ex((ip, port))
        sock.close()
        return result == 0
    except Exception:
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("VERIFICACION DE CONEXION WAPMONEY")
    print("=" * 50)
    print()
    
    # Obtener IP local
    local_ip = get_local_ip()
    if local_ip:
        print(f"✓ IP local detectada: {local_ip}")
    else:
        print("✗ No se pudo detectar la IP local")
        print("  Ejecuta: ipconfig | findstr IPv4")
        exit(1)
    
    print()
    print("Verificando puerto 5000...")
    
    # Verificar localhost
    if check_port_open("127.0.0.1", 5000):
        print("✓ Puerto 5000 abierto en localhost (127.0.0.1)")
    else:
        print("✗ Puerto 5000 NO está abierto en localhost")
        print("  Asegúrate de que Flask está corriendo con: python app.py")
        exit(1)
    
    # Verificar IP local
    if check_port_open(local_ip, 5000):
        print(f"✓ Puerto 5000 abierto en {local_ip}")
        print()
        print("=" * 50)
        print("URLs para acceder desde el teléfono:")
        print("=" * 50)
        print(f"  http://{local_ip}:5000")
        print()
        print("Si no puedes acceder desde el teléfono:")
        print("  1. Verifica que ambos están en la misma red")
        print("  2. Ejecuta abrir_firewall.bat como Administrador")
        print("  3. O desactiva temporalmente el firewall de Windows")
        print("=" * 50)
    else:
        print(f"✗ Puerto 5000 NO está abierto en {local_ip}")
        print()
        print("SOLUCION:")
        print("  1. Verifica que Flask está corriendo: python app.py")
        print("  2. Ejecuta abrir_firewall.bat como Administrador")
        print("  3. O desactiva temporalmente el firewall de Windows")
