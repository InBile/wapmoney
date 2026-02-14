"""
Endpoints de autenticación con JWT.
- Login: genera token único por usuario+dispositivo
- Logout: invalida token actual
- Sesiones completamente independientes por dispositivo
"""

from flask import render_template, request, redirect, url_for, flash, make_response, jsonify, g, session
from werkzeug.security import check_password_hash

try:
    from ..models import db
    from ..models.user import User
except ImportError:
    from models import db
    from models.user import User

try:
    from ..utils.jwt_manager import (
        create_jwt_token,
        set_token_cookie,
        clear_token_cookie,
        extract_token_from_request,
        require_jwt_auth,
    )
except ImportError:
    from utils.jwt_manager import (
        create_jwt_token,
        set_token_cookie,
        clear_token_cookie,
        extract_token_from_request,
        require_jwt_auth,
    )


def register_auth_routes(app):
    """Registrar todas las rutas de autenticación."""
    
    @app.route('/login/user', methods=['GET', 'POST'])
    def login_user():
        """
        Login para usuarios normales con teléfono.
        Genera JWT token único para este dispositivo.
        """
        if request.method == 'GET':
            return render_template('auth_login_user.html')
        
        # POST: procesar login
        phone = request.form.get('phone', '').strip()
        password = request.form.get('password', '')
        
        if not phone or not password:
            flash('Teléfono y contraseña son requeridos', 'error')
            return redirect(url_for('login_user'))
        
        # Buscar usuario
        user = User.query.filter_by(phone=phone).first()
        
        if not user or not check_password_hash(user.password_hash, password):
            flash('Teléfono o contraseña incorrectos', 'error')
            return redirect(url_for('login_user'))
        
        if not user.is_active:
            flash('Cuenta desactivada', 'error')
            return redirect(url_for('login_user'))
        
        # Generar token JWT único para este dispositivo
        token, device_id, expiry = create_jwt_token(
            user_id=user.id,
            user_role='user',
            phone_or_email=phone,
        )
        
        # ✅ SINCRONIZAR: Establecer session['user_id'] para compatibilidad con decoradores antiguos
        try:
            session['user_id'] = user.id
            session['role'] = user.role
            session.modified = True
        except Exception:
            pass  # Si hay error estableciendo session, continuar de todas formas
        
        # Crear respuesta
        response = make_response(redirect(url_for('dashboard')))
        
        # Setear token en cookies (HttpOnly, Secure)
        response = set_token_cookie(response, token, device_id)
        
        flash(f'Bienvenido, {user.full_name or "usuario"}!', 'success')
        return response
    
    
    @app.route('/login/business', methods=['GET', 'POST'])
    def login_business():
        """
        Login para negocios con email.
        Genera JWT token único para este dispositivo.
        """
        if request.method == 'GET':
            return render_template('auth_login_business.html')
        
        # POST: procesar login
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        
        if not email or not password:
            flash('Email y contraseña son requeridos', 'error')
            return redirect(url_for('login_business'))
        
        # Buscar usuario
        user = User.query.filter_by(email=email).first()
        
        if not user or not check_password_hash(user.password_hash, password):
            flash('Email o contraseña incorrectos', 'error')
            return redirect(url_for('login_business'))
        
        if not user.is_active:
            flash('Cuenta desactivada', 'error')
            return redirect(url_for('login_business'))
        
        if user.role != 'business':
            flash('Esta cuenta no es de negocio', 'error')
            return redirect(url_for('login_business'))
        
        # Generar token JWT único para este dispositivo
        token, device_id, expiry = create_jwt_token(
            user_id=user.id,
            user_role='business',
            phone_or_email=email,
        )
        
        # ✅ SINCRONIZAR: Establecer session['user_id'] para compatibilidad con decoradores antiguos
        try:
            session['user_id'] = user.id
            session['role'] = user.role
            session.modified = True
        except Exception:
            pass  # Si hay error estableciendo session, continuar de todas formas
        
        # Crear respuesta
        response = make_response(redirect(url_for('dashboard')))
        
        # Setear token en cookies (HttpOnly, Secure)
        response = set_token_cookie(response, token, device_id)
        
        flash(f'Bienvenido, {user.business_name or "negocio"}!', 'success')
        return response
    
    
    @app.route('/admin/login', methods=['GET', 'POST'])
    def login_admin():
        """
        Login para administradores.
        Genera JWT token único para este dispositivo.
        """
        if request.method == 'GET':
            return render_template('auth_login_admin.html')
        
        # POST: procesar login
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        
        if not email or not password:
            flash('Email y contraseña son requeridos', 'error')
            return redirect(url_for('login_admin'))
        
        # Buscar usuario
        user = User.query.filter_by(email=email).first()
        
        if not user or not check_password_hash(user.password_hash, password):
            flash('Email o contraseña incorrectos', 'error')
            return redirect(url_for('login_admin'))
        
        if not user.is_active:
            flash('Cuenta desactivada', 'error')
            return redirect(url_for('login_admin'))
        
        if user.role != 'admin':
            flash('Acceso denegado - no es administrador', 'error')
            return redirect(url_for('login_admin'))
        
        # Generar token JWT único para este dispositivo
        token, device_id, expiry = create_jwt_token(
            user_id=user.id,
            user_role='admin',
            phone_or_email=email,
        )
        
        # ✅ SINCRONIZAR: Establecer session['user_id'] para compatibilidad con decoradores antiguos
        try:
            session['user_id'] = user.id
            session['role'] = user.role
            session.modified = True
        except Exception:
            pass  # Si hay error estableciendo session, continuar de todas formas
        
        # Crear respuesta
        response = make_response(redirect(url_for('admin_dashboard')))
        
        # Setear token en cookies (HttpOnly, Secure)
        response = set_token_cookie(response, token, device_id)
        
        flash('Acceso administrativo concedido', 'success')
        return response
    
    
    @app.route('/logout', methods=['GET', 'POST'])
    def logout():
        """
        Logout - invalida token actual y limpia session.
        Este dispositivo queda deslogueado inmediatamente.
        Otros dispositivos del mismo usuario NO se afectan.
        """
        response = make_response(redirect(url_for('index')))
        
        # Limpiar session completamente
        session.clear()
        
        # Eliminar token de cookies
        response = clear_token_cookie(response)
        
        flash('Sesión cerrada correctamente', 'success')
        return response
