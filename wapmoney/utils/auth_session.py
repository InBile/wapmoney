"""
Middleware robusto de autenticación - Valida CONTRA LA BASE DE DATOS

PRINCIPIO: La cookie es solo un identificador. 
          La VERDAD está en la tabla Session en la BD.
          
Cada request:
1. Obtiene token de cookie
2. Busca en tabla Session
3. Valida que sea válido (no revocado, no expirado, no conflictivo)
4. Carga en g.user
5. Rechaza si no cumple

Esto PREVIENE que dos dispositivos compartan sesión.
"""

from functools import wraps
from flask import session, redirect, url_for, flash, request, g, make_response
from ..models.user import User
from ..models.session import Session
from ..models import db
from werkzeug.security import check_password_hash


def get_session_token(req):
    """Obtener token de sesión desde:
    1. Cookie ('wap_token')
    2. Header Authorization
    """
    token = req.cookies.get('wap_token')
    if not token:
        # Fallback: buscar en Authorization header
        auth = req.headers.get('Authorization', '')
        if auth.startswith('Bearer '):
            token = auth[7:]
    return token


def validate_session_token(token):
    """
    Validar token contra tabla Session en BD.
    
    Retorna:
        (User object, Session object) si válido
        (None, None) si inválido
    """
    if not token:
        return None, None
    
    # Buscar sesión en BD
    session_obj = Session.query.filter_by(token=token).first()
    if not session_obj:
        return None, None
    
    # Validar que sea válida
    if not session_obj.is_valid():
        # Sesión inválida: revocada, expirada, conflictiva
        return None, None
    
    # Cargar usuario
    user = User.query.get(session_obj.user_id)
    if not user or not user.is_active:
        return None, None
    
    # ✅ Sesión válida
    return user, session_obj


def require_valid_session(f):
    """
    Decorador: requiere sesión válida (validada contra BD).
    
    Carga en g.user y g.session_obj si es válido.
    Redirige a login si no.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = get_session_token(request)
        user, session_obj = validate_session_token(token)
        
        if not user or not session_obj:
            flash('Sesión inválida o expirada. Por favor inicia sesión.', 'danger')
            return redirect(url_for('login_user'))
        
        # ✅ Válido: cargar en contexto
        g.user = user
        g.session_obj = session_obj
        session_obj.update_activity()
        
        return f(*args, **kwargs)
    
    return decorated_function


def require_admin(f):
    """Requiere usuario admin con sesión válida."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = get_session_token(request)
        user, session_obj = validate_session_token(token)
        
        if not user:
            flash('Acceso denegado. Inicia sesión.', 'danger')
            return redirect(url_for('admin_login'))
        
        if user.role != 'admin':
            flash('Acceso denegado. Solo administradores.', 'danger')
            return redirect(url_for('login_user'))
        
        g.user = user
        g.session_obj = session_obj
        session_obj.update_activity()
        
        return f(*args, **kwargs)
    
    return decorated_function


def require_business(f):
    """Requiere usuario business con sesión válida."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = get_session_token(request)
        user, session_obj = validate_session_token(token)
        
        if not user:
            flash('Acceso denegado. Inicia sesión.', 'danger')
            return redirect(url_for('login_business'))
        
        if user.role != 'business':
            flash('Acceso denegado. Solo comercios.', 'danger')
            return redirect(url_for('login_user'))
        
        g.user = user
        g.session_obj = session_obj
        session_obj.update_activity()
        
        return f(*args, **kwargs)
    
    return decorated_function


def require_user(f):
    """Requiere usuario normal con sesión válida."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = get_session_token(request)
        user, session_obj = validate_session_token(token)
        
        if not user:
            flash('Acceso denegado. Inicia sesión.', 'danger')
            return redirect(url_for('login_user'))
        
        if user.role != 'user':
            flash('Acceso denegado. Solo usuarios.', 'danger')
            return redirect(url_for('login_user'))
        
        g.user = user
        g.session_obj = session_obj
        session_obj.update_activity()
        
        return f(*args, **kwargs)
    
    return decorated_function


class RobustAuthMiddleware:
    """
    Middleware de autenticación robusto.
    
    En cada request:
    1. Valida token contra BD
    2. Rechaza si es inválido/conflictivo/expirado
    3. Carga usuario en g.user
    """
    
    def __init__(self, app):
        self.app = app
        self.app.before_request(self.validate_before_request)
    
    def validate_before_request(self):
        """Se ejecuta antes de CADA request."""
        
        # Rutas públicas (no requieren autenticación)
        public_routes = {
            'index', 'login_user', 'login_business', 'admin_login',
            'register_user', 'register_business', 'legal_terms', 'about'
        }
        
        # Rutas estáticas
        if request.endpoint and request.endpoint.startswith('static'):
            return
        
        # Si es ruta pública, permitir
        if request.endpoint in public_routes:
            return
        
        # Para otras rutas, validar token
        token = get_session_token(request)
        user, session_obj = validate_session_token(token)
        
        if user and session_obj:
            # ✅ Sesión válida
            g.user = user
            g.session_obj = session_obj
            session_obj.update_activity()
            return
        
        # ❌ Sin sesión válida
        # Para rutas que lo necesiten, será rechazado por decorador
        # Para other rutas públicas, se permite
        if request.endpoint:
            if not request.endpoint.startswith(('static', 'index', 'login', 'register')):
                # Es una ruta que requiere autenticación
                flash('Por favor inicia sesión.', 'warning')
                return redirect(url_for('login_user'))


def name_required(f):
    """
    Decorador: requiere que el usuario tenga nombre completado.
    
    Se usa con otros decoradores (@require_valid_session, @require_user, etc).
    Si no tiene nombre, redirige a /profile/complete.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user = g.get('user')
        
        if not user:
            flash('Por favor inicia sesión.', 'danger')
            return redirect(url_for('login_user'))
        
        # Admin no necesita nombre
        if user.role == 'admin':
            return f(*args, **kwargs)
        
        # Para otros roles, validar nombre
        if not user.full_name:
            if request.endpoint != 'complete_profile':
                flash('Por favor completa tu perfil con tu nombre.', 'warning')
                return redirect(url_for('complete_profile'))
        
        return f(*args, **kwargs)
    
    return decorated_function


def get_current_user():
    """Helper para obtener usuario actual."""
    return g.get('user')


def get_current_session():
    """Helper para obtener sesión actual."""
    return g.get('session_obj')
