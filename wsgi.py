"""
WSGI entry point para Render.com
Configuración correcta para producción con gunicorn
Importa wapmoney.app como paquete para soportar imports relativos
"""

import os
import sys

# Importar app como paquete (no como módulo directo)
from wapmoney.app import create_app

# Crear la aplicación
app = create_app()

if __name__ == "__main__":
    # Ejecutar localmente para desarrollo
    # Gunicorn en producción: gunicorn --bind 0.0.0.0:$PORT wsgi:app
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)), debug=False)
