"""
Rutas de autenticación - Crean sesiones REALES en BD

Cuando alguien inicia sesión:
1. Se validan credenciales
2. Se CREA un registro en tabla Session
3. Se devuelve token único
4. Token se almacena en cookie
5. Se establece session['user_id'] para compatibilidad con decoradores antiguos
6. En próximos requests, se valida token contra BD

Cada dispositivo:
- Gets su propio token
- Token está en tabla Session
- Si otro dispositivo inicia sesión, conflictúa la sesión anterior
"""

from flask import render_template, request, redirect, url_for, flash, make_response, session
from werkzeug.security import check_password_hash
from ..models.user import User
from ..models.session import Session
from ..models import db
from datetime import datetime


def register_auth_routes(app):
    """Registrar todas las rutas de autenticación."""
    
    @app.route("/login/user", methods=["GET", "POST"], endpoint='login_user')
    def login_user():
        """Login de usuario por teléfono."""
        if request.method == "POST":
            phone = (request.form.get("phone") or "").strip()
            password = request.form.get("password")
            
            if not phone or not password:
                flash('Teléfono y contraseña requeridos.', 'danger')
                return redirect(url_for('login_user'))
            
            # Buscar usuario
            user = User.query.filter_by(phone=phone, role='user').first()
            
            # Validar credenciales
            if not user or not check_password_hash(user.password_hash, password):
                flash('Teléfono o contraseña incorrectos.', 'danger')
                return redirect(url_for('login_user'))
            
            if not user.is_active:
                flash('Cuenta desactivada. Contacta soporte.', 'danger')
                return redirect(url_for('login_user'))
            
            # ✅ CREAR SESIÓN EN BD (token único para este dispositivo)
            session_obj = Session.create_for_user(
                user_id=user.id,
                user_agent=request.headers.get('User-Agent', ''),
                ip_address=request.remote_addr,
                ttl_days=30,
                handle_conflicts=True  # Revoca sesiones antiguas de este usuario
            )
            
            # ✅ SINCRONIZAR: Establecer session['user_id'] para compatibilidad con decoradores antiguos
            try:
                session['user_id'] = user.id
                session['role'] = user.role
                session.modified = True  # Forzar Flask a guardar la sesión
            except Exception as e:
                app.logger.warning(f"Error setting session: {e}")  # Loguear pero continuar
            
            # Devolver token en cookie segura
            response = make_response(redirect(url_for('dashboard')))
            response.set_cookie(
                'wap_token',
                session_obj.token,
                max_age=30*24*60*60,  # 30 días
                secure=True,
                httponly=True,  # ✅ JS no puede acceder (previene XSS)
                samesite='Lax'  # CSRF protection
            )
            
            flash(f'¡Bienvenido {user.full_name or "usuario"}!', 'success')
            return response
        
        return render_template('auth_login_user.html')
    
    
    @app.route("/login/business", methods=["GET", "POST"], endpoint='login_business')
    def login_business():
        """Login de comercio por email."""
        if request.method == "POST":
            email = (request.form.get("email") or "").strip()
            password = request.form.get("password")
            
            if not email or not password:
                flash('Email y contraseña requeridos.', 'danger')
                return redirect(url_for('login_business'))
            
            user = User.query.filter_by(email=email, role='business').first()
            
            if not user or not check_password_hash(user.password_hash, password):
                flash('Email o contraseña incorrectos.', 'danger')
                return redirect(url_for('login_business'))
            
            if not user.is_active:
                flash('Cuenta desactivada. Contacta soporte.', 'danger')
                return redirect(url_for('login_business'))
            
            # ✅ CREAR SESIÓN EN BD
            session_obj = Session.create_for_user(
                user_id=user.id,
                user_agent=request.headers.get('User-Agent', ''),
                ip_address=request.remote_addr,
                ttl_days=30,
                handle_conflicts=True
            )
            
            # ✅ SINCRONIZAR: Establecer session['user_id'] para compatibilidad con decoradores antiguos
            try:
                session['user_id'] = user.id
                session['role'] = user.role
                session.modified = True  # Forzar Flask a guardar la sesión
            except Exception as e:
                app.logger.warning(f"Error setting session: {e}")  # Loguear pero continuar
            
            response = make_response(redirect(url_for('dashboard')))
            response.set_cookie(
                'wap_token',
                session_obj.token,
                max_age=30*24*60*60,
                secure=True,
                httponly=True,
                samesite='Lax'
            )
            
            flash('¡Bienvenido al panel de comercio!', 'success')
            return response
        
        return render_template('auth_login_business.html')
    
    
    @app.route("/admin/login", methods=["GET", "POST"], endpoint='admin_login')
    def admin_login():
        """Login de admin por email."""
        if request.method == "POST":
            email = (request.form.get("email") or "").strip()
            password = request.form.get("password")
            
            if not email or not password:
                flash('Email y contraseña requeridos.', 'danger')
                return redirect(url_for('admin_login'))
            
            user = User.query.filter_by(email=email, role='admin').first()
            
            if not user or not check_password_hash(user.password_hash, password):
                flash('Email o contraseña incorrectos.', 'danger')
                return redirect(url_for('admin_login'))
            
            if not user.is_active:
                flash('Cuenta desactivada.', 'danger')
                return redirect(url_for('admin_login'))
            
            # ✅ CREAR SESIÓN EN BD
            session_obj = Session.create_for_user(
                user_id=user.id,
                user_agent=request.headers.get('User-Agent', ''),
                ip_address=request.remote_addr,
                ttl_days=30,
                handle_conflicts=True
            )
            
            # ✅ SINCRONIZAR: Establecer session['user_id'] para compatibilidad con decoradores antiguos
            try:
                session['user_id'] = user.id
                session['role'] = user.role
                session.modified = True  # Forzar Flask a guardar la sesión
            except Exception as e:
                app.logger.warning(f"Error setting session: {e}")  # Loguear pero continuar
            
            response = make_response(redirect(url_for('admin_dashboard')))
            response.set_cookie(
                'wap_token',
                session_obj.token,
                max_age=30*24*60*60,
                secure=True,
                httponly=True,
                samesite='Lax'
            )
            
            flash('¡Acceso admin concedido!', 'success')
            return response
        
        return render_template('auth_login_admin.html')
    
    
    @app.route("/logout", methods=["GET", "POST"])
    def logout():
        """Cerrar sesión (este dispositivo) - ROBUSTO."""
        # 1. Revocar token de sesión en BD
        token = request.cookies.get('wap_token')
        if token:
            session_obj = Session.query.filter_by(token=token).first()
            if session_obj:
                session_obj.revoke("Logout manual")
        
        # 2. Limpiar session Flask completamente ANTES de redirect
        session.clear()  # ✅ Limpia TODOS los datos de sesión
        
        # 3. Crear respuesta con redirección a index
        response = make_response(redirect(url_for('index')))
        
        # 4. Borrar cookie del token
        response.set_cookie('wap_token', '', max_age=0)
        
        # 5. Mostrar flash confirmation
        flash('Sesión cerrada correctamente.', 'success')
        return response
    
    
    @app.route("/logout/all", methods=["GET", "POST"])
    def logout_all():
        """Cerrar sesión en TODOS los dispositivos - ROBUSTO."""
        token = request.cookies.get('wap_token')
        if not token:
            flash('No hay sesión activa.', 'warning')
            return redirect(url_for('index'))
        
        session_obj = Session.query.filter_by(token=token).first()
        if not session_obj:
            flash('Sesión inválida.', 'danger')
            return redirect(url_for('index'))
        
        # ✅ Revocar TODAS las sesiones del usuario
        user_id = session_obj.user_id
        Session.revoke_all_user_sessions(user_id, "Logout global")
        
        # ✅ Limpiar session Flask completamente
        session.clear()
        
        # ✅ Crear respuesta
        response = make_response(redirect(url_for('index')))
        response.set_cookie('wap_token', '', max_age=0)
        
        flash('Sesión cerrada en todos los dispositivos.', 'success')
        return response
