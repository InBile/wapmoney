# 🚀 GUÍA PARA USAR WAPMONEY

## ✅ Mejoras Implementadas

### 1. WebSocket Real (Tiempo Real)
- ✅ Flask-SocketIO integrado
- ✅ Notificaciones instantáneas de transacciones
- ✅ Indicador de conexión en vivo
- ✅ Fallback a polling si WebSocket falla

### 2. Validación de Nombre Obligatorio
- ✅ Usuarios sin nombre no pueden acceder
- ✅ Se redirigen a `/profile/complete`
- ✅ Admins no necesitan nombre
- ✅ Mensaje claro en la interfaz

### 3. Página para Completar Perfil
- ✅ Interfaz amigable
- ✅ Validación del lado del cliente y servidor
- ✅ Redirección automática al dashboard

---

## 🌐 Deployment en Render

### Pasos para desplegar en Render:

1. **Conectar tu repositorio GitHub a Render**
   - Ve a https://render.com
   - Conecta tu repositorio de GitHub
   - Selecciona rama `main` o la que uses

2. **Crear un PostgreSQL**
   - En Render, crea un servicio PostgreSQL
   - Ten lista la URL de forma: `postgresql://user:password@host:5432/dbname`

3. **Configurar variables de entorno en Render**
   ```
   DATABASE_URL=postgresql://user:password@host:5432/wapmoney
   WAPMONEY_SECRET_KEY=tu-clave-secreta-super-segura-aqui
   FLASK_ENV=production
   PYTHONUNBUFFERED=TRUE
   ```

4. **Build Command** (usar el del render.yaml)
   ```
   pip install -r wapmoney/requirements.txt
   ```

5. **Start Command** (usar el del render.yaml)
   ```
   gunicorn --worker-class eventlet -w 1 --bind 0.0.0.0:$PORT wsgi:app
   ```

---

## 🏠 Ejecutar Localmente

### Prerequisitos:
- Python 3.11+
- pip
- PostgreSQL instalado (opcional, usa SQLite para desarrollo)

### Instalación:

```bash
# Navegar a la carpeta del proyecto
cd wapmoney.github.io-main

# Crear entorno virtual
python -m venv .venv

# Activar entorno virtual (Windows)
.venv\Scripts\activate

# Activar entorno virtual (Mac/Linux)
source .venv/bin/activate

# Instalar dependencias
pip install -r wapmoney/requirements.txt

# Navegar a la carpeta de la app
cd wapmoney

# Ejecutar la app
python app.py
```

La app estará disponible en: **http://localhost:5000**

### Con PostgreSQL local (opcional):

```bash
# Crear base de datos
createdb wapmoney

# Establecer DATABASE_URL
export DATABASE_URL="postgresql://usuario:password@localhost/wapmoney"

# Ejecutar app
python app.py
```

---

## 📱 Usar la Plataforma

### Admin
- **Email:** `admin@wapmoney.local`
- **Contraseña:** `admin123`
- **URL:** `http://localhost:5000/admin/login`

(Cambiar contraseña en producción)

### Crear Cuenta (Usuario Regular)
1. Ir a http://localhost:5000/register/user
2. Llenar el formulario con teléfono, email y contraseña
3. Serás redirigido a `/profile/complete` para agregar tu nombre
4. Después de añadir el nombre, podrás usar todas las funciones

### Crear Cuenta (Comercio)
1. Ir a http://localhost:5000/register/business
2. Llenar el formulario
3. Agregar el nombre en el perfil
4. Acceder a la sección de ventas

---

## 🔌 WebSocket en Tiempo Real

El indicador en la esquina inferior izquierda muestra el estado:
- **Verde 🟢:** Conectado (notificaciones instantáneas)
- **Amarillo 🟡:** Conectando
- **Rojo 🔴:** Desconectado (intentando reconectar)

Las notificaciones se entregarán:
- **Instantáneamente** si WebSocket está conectado
- **Con polling** (cada 5 segundos) si WebSocket falla

---

## 🎨 Temas

Haz clic en el botón **☀️/🌙** en la esquina superior derecha para cambiar entre:
- **Modo Oscuro** (por defecto)
- **Modo Brillante** (tema claro)

La preferencia se guarda automáticamente.

---

## 📊 Panel Admin

Acceder a: `/admin/dashboard`

Características:
- Ver todos los usuarios (filtrable)
- Ver historial completo de cada usuario
- Estadísticas en tiempo real
- Bloquear/habilitar cuentas
- Exportar datos

---

## ⚠️ Variables de Entorno Importantes

```bash
# Para desarrollo local, crear archivo .env en wapmoney/
DATABASE_URL=sqlite:///wapmoney.db  # O tu URL de PostgreSQL
WAPMONEY_SECRET_KEY=tu-clave-super-secreta
FLASK_ENV=development
```

Para producción (Render):
- No usar `sqlite:///`
- Usar URL de PostgreSQL complete
- Cambiar la SECRET_KEY a algo único y seguro

---

## 🐛 Troubleshooting

### Error: "ModuleNotFoundError"
```bash
# Asegúrate que el .venv está activado
# Windows:
.venv\Scripts\activate

# Mac/Linux:
source .venv/bin/activate

# Reinstala dependencias
pip install -r wapmoney/requirements.txt
```

### Error: "Database connection failed"
```bash
# Verifica que PostgreSQL está corriendo (si la usas)
# O usa SQLite (por defecto):
rm DATABASE_URL  # De las variables
python app.py
```

### WebSocket no funciona
- Verifica que Socket.IO CDN se carga (console en F12)
- Comprueba que `/socket.io/socket.io.min.js` es accesible
- En Render, asegúrate de usar `--worker-class eventlet`

---

## 📝 Funciones Principales

### Transacciones
- ✅ Enviar dinero a otros usuarios
- ✅ Recibir dinero con confirmación
- ✅ Ver historial completo
- ✅ Notificaciones automáticas

### Billetera
- ✅ Ver balance en tiempo real
- ✅ Historial de movimientos
- ✅ Código QR único
- ✅ Recargas de dinero

### Admin
- ✅ Dashboard con estadísticas
- ✅ Gestión de usuarios
- ✅ Búsqueda y filtrado
- ✅ Historial detallado por usuario

---

## 🎯 Siguiente Paso

¡La plataforma está lista! Puedes empezar a:

1. Crear cuentas de usuarios
2. Hacer transacciones
3. Ver notificaciones en tiempo real
4. Administrar desde el panel admin
5. Desplegar en Render cuando esté lista

---

**¡Disfruta usando WapMoney! 🎉**
