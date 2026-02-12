# Configuración de Gunicorn para producción con 50,000+ usuarios
bind = "0.0.0.0:5000"

# Workers (regla: cores * 2 + 1)
# Para una máquina con 8 cores: 8 * 2 + 1 = 17
workers = 17
worker_class = "sync"  # Cambiar a "gevent" si necesitas async puro

# Threads por worker para mejor concurrencia
threads = 4

# Tiempo máximo de ejecución de una request (segundos)
timeout = 60

# Buffer de conexión
backlog = 2048

# Keep-alive connections
keepalive = 5

# Logging
accesslog = "-"
errorlog = "-"
loglevel = "info"

# Max requests antes de reiniciar worker (evita memory leaks)
max_requests = 1000
max_requests_jitter = 100

# Umask
umask = 0

# Archivos temporales
tmp_upload_dir = None

# Procname
proc_name = "wapmoney"

# Pre-load app (cargar antes de forking)
preload_app = True

# Headers de seguridad
secure_scheme_headers = {
    'X-FORWARDED_PROTOCOL': 'ssl',
    'X-FORWARDED_PROTO': 'https',
    'X-FORWARDED_SSL': 'on',
}

# Server hooks
def on_starting(server):
    print("Gunicorn iniciando con configuración de producción...")

def when_ready(server):
    print("Gunicorn listo para aceptar conexiones")
    print(f"Workers: {server.cfg.workers}")
    print(f"Threads por worker: {server.threads}")
