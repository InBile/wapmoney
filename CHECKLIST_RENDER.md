# ✅ CHECKLIST PRE-DEPLOYMENT RENDER

Completa este checklist antes de desplegar a Render.

## 🔧 Configuración Local

- [ ] Clonar el repositorio
- [ ] Crear `.venv` y activar
- [ ] Instalar: `pip install -r wapmoney/requirements.txt`
- [ ] Ejecutar: `python app.py` sin errores
- [ ] Acceder a `http://localhost:5000` sin errores

## 🗄️ Base de datos

- [ ] PostgreSQL instalado & corriendo (si usas localmente)
- [ ] Database creada: `createdb wapmoney`
- [ ] Conexión siendo usada: `DATABASE_URL=postgresql://...`
- [ ] Migraciones aplicadas (si existen)

## 👤 Usuarios

- [ ] Admin creado con credenciales fuertes
- [ ] Cambiar email: `admin@wapmoney.local` a email real
- [ ] Cambiar contraseña default `admin123`
- [ ] Usuario de prueba creado
- [ ] Usuario de prueba puede completar perfil (agregar nombre)
- [ ] Usuario de prueba puede acceder al dashboard

## 🔌 WebSocket

- [ ] Conectar a `http://localhost:5000` & ver conexión verde
- [ ] Indicador WebSocket muestra estado correcto
- [ ] Tema oscuro/claro puede cambiar
- [ ] Notificaciones se reciben en tiempo real (si tienes 2+ navegadores abiertos, prueba enviando dinero)

## 📦 Dependencias

- [ ] requirements.txt contiene todas las librerías necesarias
- [ ] No hay conflictos de versiones
- [ ] Versiones son compatibles (Flask 3.0.0, SQLAlchemy 2.0.36, Socket.IO 5.3.5)

## 🚀 Archivos de Deployment

- [ ] `wsgi.py` existe y es correcta
- [ ] `render.yaml` tiene configuración correcta:
  - [ ] Build command: `pip install -r wapmoney/requirements.txt`
  - [ ] Start command: `gunicorn --worker-class eventlet -w 1 --bind 0.0.0.0:$PORT wsgi:app`
  - [ ] Variables de entorno definidas
- [ ] `.dockerignore` existe (para optimizar build)

## 🌐 Render Dashboard

- [ ] Cuenta en Render.com creada
- [ ] GitHub repositorio conectado a Render
- [ ] PostgreSQL 15 servicio creado
- [ ] Web service creado apuntando a GitHub
- [ ] Todas las variables de entorno configuradas:
  ```
  DATABASE_URL=postgresql://usuario:password@host:5432/wapmoney
  WAPMONEY_SECRET_KEY=algo-super-seguro-y-largo-32-caracteres-minimo
  FLASK_ENV=production
  PYTHONUNBUFFERED=TRUE
  ```

## 📝 Última Verificación

- [ ] No hay archivos sensibles en git (secretos, contraseñas)
- [ ] `.gitignore` incluye: `.env`, `.venv/`, `*.pyc`, `__pycache__/`, `instance/`
- [ ] README actualizado con instrucciones
- [ ] Código sin errores de syntax: `python -m py_compile wapmoney/**/*.py`
- [ ] Todos los cambios pusheados a GitHub

## 🚀 Deploy

- [ ] Hacer push de cambios: `git push origin main`
- [ ] Ir a Render dashboard
- [ ] Desplegar automáticamente O trigger manual
- [ ] Ver logs sin errores
- [ ] Acceder a URL de Render
- [ ] Probar login y transacciones
- [ ] Verificar WebSocket conecta (indicador verde)
- [ ] Probar notificaciones en tiempo real

## ⚠️ Problemas Comunes

Si ves estos errores, aquí está la solución:

### `ModuleNotFoundError: No module named 'flask'`
```bash
pip install -r wapmoney/requirements.txt
```

### `ProgrammingError: relation "user" does not exist`
- La tabla no existe. Crear manualmente o usar Flask-Migrate

### `WebSocket connection failed`
- Verificar que `render.yaml` tiene `--worker-class eventlet`
- Socket.IO CDN se debe cargar desde `https://cdn.socket.io/`

### `AttributeError: 'NoneType' object has no attribute 'emit'`
- `socketio` global no está inicializado
- Verificar que `app.py` tiene `global socketio` en `create_app()`

---

## 📞 Contacto/Ayuda

Si todo funciona localmente pero falla en Render:
1. Ver logs en Render dashboard (sección "Logs")
2. Verificar variables de entorno
3. Verificar DATABASE_URL está correcta
4. Hacer rebuild: en Render, "Redeploy"

---

**Última actualización:** 2024
**Estado:** Listo para Render
