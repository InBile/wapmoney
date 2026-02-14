"""
WapMoney Authentication Decorators
Decoradores y middlewares para validación de autenticación y perfiles
"""

from functools import wraps
from flask import session, redirect, url_for, flash, request

try:
    from ..models.user import User
    from ..models import db
except ImportError:
    from models.user import User
    from models import db


def login_required(f):
    """Decorador para requerir login."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Por favor inicia sesión primero.', 'danger')
            return redirect(url_for('login_user'))
        return f(*args, **kwargs)
    return decorated_function


def name_required(f):
    """
    Decorador para validar que el usuario tenga nombre.
    Si no tiene nombre, lo redirige a la página de actualización de perfil.
    Excepto para admin.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Por favor inicia sesión primero.', 'danger')
            return redirect(url_for('login_user'))
        
        user = User.query.get(session.get('user_id'))
        
        # Admin no necesita nombres
        if user and user.role == 'admin':
            return f(*args, **kwargs)
        
        # Validar que el usuario tenga nombre
        if not user or not user.full_name:
            if request.endpoint != 'complete_profile':
                flash('Por favor completa tu perfil con tu nombre para continuar.', 'warning')
                return redirect(url_for('complete_profile'))
        
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    """Decorador para requerir rol de admin."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Acceso denegado. Por favor inicia sesión.', 'danger')
            return redirect(url_for('login_user'))
        
        user = User.query.get(session.get('user_id'))
        if not user or user.role != 'admin':
            flash('No tienes permiso para acceder a esta página.', 'danger')
            return redirect(url_for('dashboard'))
        
        return f(*args, **kwargs)
    return decorated_function


def business_required(f):
    """Decorador para requerir rol de negocio."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Acceso denegado. Por favor inicia sesión.', 'danger')
            return redirect(url_for('login_business'))
        
        user = User.query.get(session.get('user_id'))
        if not user or user.role != 'business':
            flash('Esta funcionalidad es solo para negocios.', 'danger')
            return redirect(url_for('dashboard'))
        
        return f(*args, **kwargs)
    return decorated_function


class AuthMiddleware:
    """Middleware para validar autenticación en cada request."""
    
    def __init__(self, app):
        self.app = app
        self.app.before_request(self.before_request)
    
    def before_request(self):
        """Se ejecuta antes de cada request."""
        # Rutas públicas que no necesitan autenticación
        public_routes = [
            'index', 'login_user', 'login_business', 'register_user', 
            'register_business', 'admin_login', 'legal_terms', 'about'
        ]
        
        # Si es una ruta pública, permitir acceso
        if request.endpoint in public_routes:
            return
        
        # Si es una ruta de static files, permitir acceso
        if request.endpoint and request.endpoint.startswith('static'):
            return
        
        # Si es complete_profile, permitir aunque no tenga nombre
        if request.endpoint == 'complete_profile':
            return
        
        # Para resto de rutas, validar login y nombre
        if request.endpoint:
            if 'user_id' not in session:
                flash('Por favor inicia sesión primero.', 'danger')
                return redirect(url_for('login_user'))
            
            user = User.query.get(session.get('user_id'))
            
            # Si no es admin y no tiene nombre, redirigir a completar perfil
            if user and user.role != 'admin' and not user.full_name:
                if request.endpoint != 'complete_profile':
                    return redirect(url_for('complete_profile'))


class SocketIOAuth:
    """Middleware para autenticación en WebSocket."""
    
    def __init__(self, socketio):
        self.socketio = socketio
        self.connected_users = {}
    
    def get_user_from_request(self):
        """Obtener usuario del contexto actual."""
        from flask import session as flask_session
        user_id = flask_session.get('user_id')
        if user_id:
            return User.query.get(user_id)
        return None
    
    def register_user_connection(self, user_id, sid):
        """Registrar conexión de usuario."""
        if user_id not in self.connected_users:
            self.connected_users[user_id] = []
        self.connected_users[user_id].append(sid)
    
    def unregister_user_connection(self, user_id, sid):
        """Desregistrar conexión de usuario."""
        if user_id in self.connected_users:
            if sid in self.connected_users[user_id]:
                self.connected_users[user_id].remove(sid)
            if not self.connected_users[user_id]:
                del self.connected_users[user_id]
    
    def is_user_online(self, user_id):
        """Verificar si un usuario está conectado."""
        return user_id in self.connected_users and len(self.connected_users[user_id]) > 0
    
    def get_user_sids(self, user_id):
        """Obtener todos los SIDs de un usuario."""
        return self.connected_users.get(user_id, [])
