"""
WSGI entry point para Render.com
Configuración correcta para producción con gunicorn
"""

import os
import sys

# Agregar el directorio de wapmoney al path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'wapmoney'))

from app import create_app, socketio

# Crear la aplicación (socketio se inicializa dentro de create_app)
app = create_app()

# socketio está disponible como variable global desde app.py
if __name__ == "__main__":
    # Ejecutar con gunicorn en producción:
    # gunicorn --worker-class eventlet -w 1 --bind 0.0.0.0:$PORT wsgi:app
    # O para desarrollo con socketio:
    # python -m socketio run wsgi:app
    if socketio:
        socketio.run(app, host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
    else:
        app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
