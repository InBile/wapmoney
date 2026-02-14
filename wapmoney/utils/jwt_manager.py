"""
Sistema de autenticación JWT stateless.
Cada dispositivo/sesión obtiene un token único.
Totalmente independiente - evita contaminación de sesiones.
"""

import jwt
import secrets
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify, make_response, g

try:
    from ..config import DevConfig
except ImportError:
    from config import DevConfig

# Token expiration time (24 hours)
TOKEN_EXPIRY_HOURS = 24
TOKEN_SECRET = DevConfig.SECRET_KEY


def generate_device_id():
    """Generar ID único para dispositivo."""
    return secrets.token_urlsafe(32)


def create_jwt_token(user_id, user_role, phone_or_email, device_id=None):
    """
    Crear JWT token único para usuario+dispositivo.
    
    Args:
        user_id: ID único del usuario
        user_role: Rol del usuario (user/business/admin)
        phone_or_email: Identificador del usuario
        device_id: ID único del dispositivo (generado si no existe)
    
    Returns:
        Tuple: (token_string, device_id, expiry_datetime)
    """
    if device_id is None:
        device_id = generate_device_id()
    
    payload = {
        'user_id': user_id,
        'user_role': user_role,
        'phone_or_email': phone_or_email,
        'device_id': device_id,
        'issued_at': datetime.utcnow().isoformat(),
        'exp': datetime.utcnow() + timedelta(hours=TOKEN_EXPIRY_HOURS),
    }
    
    token = jwt.encode(payload, TOKEN_SECRET, algorithm='HS256')
    expiry = payload['exp']
    
    return token, device_id, expiry


def verify_jwt_token(token):
    """
    Verificar validez del JWT token.
    
    Returns:
        Tuple: (is_valid, payload_dict or error_message)
    """
    try:
        payload = jwt.decode(token, TOKEN_SECRET, algorithms=['HS256'])
        return True, payload
    except jwt.ExpiredSignatureError:
        return False, "Token expirado"
    except jwt.InvalidTokenError as e:
        return False, f"Token inválido: {str(e)}"


def extract_token_from_request(req):
    """
    Extraer token JWT de:
    1. Cookie 'wap_token'
    2. Header Authorization (Bearer token)
    """
    # Intentar desde cookie (preferido para navegadores)
    token = req.cookies.get('wap_token')
    if token:
        return token
    
    # Intentar desde header Authorization
    auth_header = req.headers.get('Authorization', '')
    if auth_header.startswith('Bearer '):
        return auth_header[7:]  # Remover 'Bearer ' prefix
    
    return None


def require_jwt_auth(f):
    """
    Decorador para proteger endpoints que requieren JWT válido.
    Carga el usuario en g.user (request-scoped).
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = extract_token_from_request(request)
        
        if not token:
            return jsonify({'error': 'No token provided'}), 401
        
        is_valid, result = verify_jwt_token(token)
        
        if not is_valid:
            return jsonify({'error': result}), 401
        
        # Cargar usuario en contexto global (request-scoped)
        g.user = {
            'id': result['user_id'],
            'role': result['user_role'],
            'phone_or_email': result['phone_or_email'],
            'device_id': result['device_id'],
        }
        g.token = token
        
        return f(*args, **kwargs)
    
    return decorated_function


def require_role(required_role):
    """
    Decorador para validar rol específico.
    Debe usarse después de @require_jwt_auth.
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not hasattr(g, 'user') or not g.user:
                return jsonify({'error': 'Unauthorized'}), 401
            
            if g.user['role'] != required_role:
                return jsonify({'error': 'Forbidden - insufficient permissions'}), 403
            
            return f(*args, **kwargs)
        
        return decorated_function
    
    return decorator


def set_token_cookie(response, token, device_id):
    """
    Setear token en cookie HttpOnly, Secure, SameSite.
    
    Args:
        response: Flask response object
        token: JWT token string
        device_id: Identificador del dispositivo
    """
    # Cookie segura con token JWT
    response.set_cookie(
        'wap_token',
        token,
        max_age=TOKEN_EXPIRY_HOURS * 3600,
        secure=True,  # Solo HTTPS
        httponly=True,  # No accesible desde JavaScript
        samesite='Lax',  # Protección CSRF
        path='/'
    )
    
    # Cookie adicional para identificar dispositivo (no sensible)
    response.set_cookie(
        'wap_device_id',
        device_id,
        max_age=TOKEN_EXPIRY_HOURS * 3600,
        secure=True,
        samesite='Lax',
        path='/'
    )
    
    return response


def clear_token_cookie(response):
    """Eliminar token cookies al logout."""
    response.delete_cookie('wap_token', path='/')
    response.delete_cookie('wap_device_id', path='/')
    return response
