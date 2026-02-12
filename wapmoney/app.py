from flask import (
    Flask,
    render_template,
    redirect,
    url_for,
    request,
    session,
    flash,
    send_from_directory,
    jsonify,
)
import os
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
from functools import wraps
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_caching import Cache
from flask_socketio import SocketIO, emit, join_room, leave_room, disconnect
import csv
from io import StringIO

from config import DevConfig
from models import db
from models.user import User
from models.wallet import Wallet
from models.transaction import Transaction
from models.recharge_ticket import RechargeTicket
from models.invoice import Invoice
from utils.code_generator import generate_wap_code
from utils.qr_generator import generate_qr
from utils.performance import paginate_query, RateLimiter, cache
from utils.metrics import metrics
from utils.license import verify_license, ensure_license_file
from utils.auth_decorators import (
    login_required, 
    name_required, 
    admin_required, 
    business_required,
    AuthMiddleware,
    SocketIOAuth
)

# Variables globales para SocketIO
socketio = None
socketio_auth = None


def create_app():
    app = Flask(__name__, static_folder="static", template_folder="templates")
    app.config.from_object(DevConfig)

    # Verificar license/anti-tamper al iniciar
    try:
        salt = app.config.get('LICENSE_SALT')
        ensure_license_file(salt)
        if not verify_license(salt):
            raise RuntimeError('License verification failed: aplicación deshabilitada.')
    except Exception as e:
        # Log y abortar arranque en caso de licencia inválida
        app.logger.error(f"License check failed: {e}")
        raise

    # Inicializar extensiones
    db.init_app(app)
    cache.init_app(app)
    
    # ==========================================
    # MIGRACIÓN AUTOMÁTICA AL INICIAR
    # ==========================================
    def ensure_full_name_column():
        """Asegura que la columna full_name existe en la tabla user."""
        try:
            from sqlalchemy import inspect, text
            
            inspector = inspect(db.engine)
            
            # Verificar si la tabla user existe
            if 'user' not in inspector.get_table_names():
                app.logger.info("Tabla 'user' no existe aún, se creará con db.create_all()")
                return False
            
            # Obtener columnas de la tabla user
            columns = [col['name'] for col in inspector.get_columns('user')]
            
            # Si full_name no existe, agregarlo
            if 'full_name' not in columns:
                app.logger.warning("⚠️  Columna 'full_name' no existe, agregándola...")
                with db.engine.connect() as connection:
                    # Agregar columna con DEFAULT NULL
                    connection.execute(text('ALTER TABLE "user" ADD COLUMN full_name VARCHAR(120) DEFAULT NULL'))
                    connection.commit()
                app.logger.info("✅ Columna 'full_name' agregada exitosamente")
                return True
            else:
                app.logger.info("✅ Tabla 'user' está actualizada con columna 'full_name'")
                return True
                
        except Exception as e:
            app.logger.error(f"Error durante migración: {e}")
            return False
    
    # Ejecutar migración antes de hacer queries
    with app.app_context():
        try:
            # Crear todas las tablas
            db.create_all()
            app.logger.info("✅ Tablas verificadas/creadas")
            
            # Asegurar que full_name existe
            ensure_full_name_column()
            
        except Exception as e:
            app.logger.error(f"Error en migración inicial: {e}")

    # Rate limiter personalizado (tu clase)
    rate_limiter = RateLimiter(max_requests=100, window=60)

    # Flask-Limiter oficial
    limiter = Limiter(
        key_func=get_remote_address,
        storage_uri=app.config.get("RATELIMIT_STORAGE_URL", "memory://"),
        default_limits=["200 per day", "50 per hour"],
        )
    limiter.init_app(app)

    # Inicializar SocketIO para WebSocket real (global)
    global socketio, socketio_auth
    socketio = SocketIO(
        app,
        cors_allowed_origins="*",
        async_mode='threading',
        ping_timeout=60,
        ping_interval=25,
        engineio_logger=False,
        socketio_logger=False
    )
    
    # SocketIO Auth
    socketio_auth = SocketIOAuth(socketio)
    
    # Auth Middleware
    auth_middleware = AuthMiddleware(app)


    @app.route("/logo/<path:filename>")
    def logo_file(filename):
        return send_from_directory(os.path.join(app.root_path, "logo"), filename)

    # -----------------------
    # Helpers
    # -----------------------
    def current_user():
        uid = session.get("user_id")
        if not uid:
            return None
        cache_key = f"user_{uid}"
        user = cache.get(cache_key)
        if user is None:
            from models.user import User
            user = User.query.get(uid)
            if user:
                cache.set(cache_key, user, timeout=300)
        return user

    def login_required(view_func):
        from functools import wraps

        @wraps(view_func)
        def wrapped(*args, **kwargs):
            if not session.get("user_id"):
                flash("Debes iniciar sesión para acceder a esta página.", "warning")
                return redirect(url_for("login_user"))
            return view_func(*args, **kwargs)

        return wrapped

    def role_required(*roles):
        from functools import wraps

        def decorator(view_func):
            @wraps(view_func)
            def wrapped(*args, **kwargs):
                user = current_user()
                if not user:
                    flash("Debes iniciar sesión para acceder a esta página.", "warning")
                    return redirect(url_for("login_user"))
                if user.role not in roles:
                    flash("No tienes permisos para acceder aquí.", "danger")
                    return redirect(url_for("index"))
                return view_func(*args, **kwargs)

            return wrapped

        return decorator

    admin_required = role_required("admin")

    @app.before_request
    def sync_session_role():
        """Mantener session['role'] sincronizado con la BD para que el menú no cambie al volver atrás."""
        if session.get("user_id"):
            # Usar caché para reducir queries
            cache_key = f"user_{session['user_id']}"
            user = cache.get(cache_key)
            if user is None:
                user = User.query.get(session["user_id"])
                if user:
                    cache.set(cache_key, user, timeout=300)
            
            if user:
                session["role"] = user.role
            else:
                session.pop("user_id", None)
                session.pop("role", None)

    @app.after_request
    def no_cache_for_pages(response):
        """Evitar caché en páginas con menú para que 'Atrás' no muestre menú incorrecto."""
        if response.content_type and "text/html" in response.content_type:
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            response.headers["Pragma"] = "no-cache"
        return response

    @app.context_processor
    def inject_current_user_and_role():
        """Inyectar usuario y rol en todas las plantillas para menús consistentes."""
        uid = session.get("user_id")
        role = session.get("role")
        if uid:
            cache_key = f"user_{uid}"
            user = cache.get(cache_key)
            if user is None:
                user = User.query.get(uid)
                if user:
                    cache.set(cache_key, user, timeout=300)
            return {"current_user_obj": user, "current_role": role or (user.role if user else None)}
        return {"current_user_obj": None, "current_role": None}

    def create_user_wallet_and_qr(user: User):
        """Crea la wallet asociada y el QR de tarjeta digital."""
        # Wallet
        wallet = Wallet(user_id=user.id, balance=0)
        db.session.add(wallet)

        # QR con URL de pago rápida usando wap_code
        if user.wap_code:
            from pathlib import Path

            qr_dir = Path(app.static_folder) / "qr"
            qr_dir.mkdir(parents=True, exist_ok=True)
            pay_url = url_for("pay_qr", wap_code=user.wap_code, _external=True)
            qr_path = qr_dir / f"{user.wap_code}.png"
            generate_qr(str(pay_url), str(qr_path))

    # -----------------------
    # Rutas públicas
    # -----------------------
    @app.route("/")
    def index():
        user = current_user()
        if user:
            if user.role == "admin":
                return redirect(url_for("admin_dashboard"))
            return redirect(url_for("dashboard"))
        return render_template("landing.html")

    # --- Registro ---
    @app.route("/register/user", methods=["GET", "POST"])
    def register_user():
        if request.method == "POST":
            full_name = request.form.get("full_name")
            phone = request.form.get("phone")
            email = request.form.get("email")
            password = request.form.get("password")

            if not full_name or not phone or not password:
                flash("Nombre completo, teléfono y contraseña son obligatorios.", "danger")
                return redirect(url_for("register_user"))

            existing = User.query.filter(
                (User.phone == phone) | (User.email == email)
            ).first()
            if existing:
                flash("Ya existe un usuario con ese teléfono o email.", "danger")
                return redirect(url_for("register_user"))

            user = User(
                full_name=full_name,
                phone=phone,
                email=email,
                password_hash=generate_password_hash(password),
                role="user",
                merchant_type=None,
                wap_code=generate_wap_code(),
                is_active=True,
            )
            db.session.add(user)
            db.session.flush()  # para tener user.id

            create_user_wallet_and_qr(user)

            db.session.commit()

            flash("Registro de usuario exitoso. Ahora puedes iniciar sesión.", "success")
            return redirect(url_for("login_user"))

        return render_template("auth_register_user.html")

    @app.route("/register/business", methods=["GET", "POST"])
    def register_business():
        if request.method == "POST":
            full_name = request.form.get("full_name")
            email = request.form.get("email")
            phone = request.form.get("phone")
            password = request.form.get("password")
            business_mode = request.form.get("business_mode") or "services"

            if not full_name or not email or not password:
                flash("Nombre del comercio, email y contraseña son obligatorios.", "danger")
                return redirect(url_for("register_business"))

            existing = User.query.filter(
                (User.email == email) | (User.phone == phone)
            ).first()
            if existing:
                flash("Ya existe una cuenta con ese email o teléfono.", "danger")
                return redirect(url_for("register_business"))

            user = User(
                full_name=full_name,
                phone=phone,
                email=email,
                password_hash=generate_password_hash(password),
                role="business",
                merchant_type=business_mode,  # 'services' o 'products'
                wap_code=generate_wap_code(),
                is_active=True,
            )
            db.session.add(user)
            db.session.flush()

            create_user_wallet_and_qr(user)

            db.session.commit()

            flash("Comercio creado con éxito. Ahora puedes iniciar sesión.", "success")
            return redirect(url_for("login_business"))

        return render_template("auth_register_business.html")

    @app.route("/login/user", methods=["GET", "POST"])
    @limiter.limit("5 per minute")  # Rate limit: máx 5 intentos por minuto
    def login_user():
        if request.method == "POST":
            phone = (request.form.get("phone") or "").strip()
            password = request.form.get("password")

            if not phone or not password:
                flash("Teléfono y contraseña requeridos.", "danger")
                return redirect(url_for("login_user"))

            user = User.query.filter_by(phone=phone, role="user").first()
            if not user or not check_password_hash(user.password_hash, password):
                flash("Credenciales incorrectas.", "danger")
                return redirect(url_for("login_user"))

            if not user.is_active:
                flash("Tu cuenta está desactivada. Contacta soporte.", "danger")
                return redirect(url_for("login_user"))

            session["user_id"] = user.id
            session["role"] = user.role
            # Cachear usuario
            cache_key = f"user_{user.id}"
            cache.set(cache_key, user, timeout=300)
            try:
                metrics.register_session(user.id)
            except Exception:
                pass
            
            flash("Has iniciado sesión.", "success")
            return redirect(url_for("dashboard"))

        return render_template("auth_login_user.html")

    @app.route("/login/business", methods=["GET", "POST"])
    @limiter.limit("5 per minute")
    def login_business():
        if request.method == "POST":
            email = (request.form.get("email") or "").strip()
            password = request.form.get("password")

            if not email or not password:
                flash("Email y contraseña requeridos.", "danger")
                return redirect(url_for("login_business"))

            user = User.query.filter_by(email=email, role="business").first()
            if not user or not check_password_hash(user.password_hash, password):
                flash("Credenciales incorrectas.", "danger")
                return redirect(url_for("login_business"))

            if not user.is_active:
                flash("Tu cuenta está desactivada. Contacta soporte.", "danger")
                return redirect(url_for("login_business"))

            session["user_id"] = user.id
            session["role"] = user.role
            cache_key = f"user_{user.id}"
            cache.set(cache_key, user, timeout=300)
            try:
                metrics.register_session(user.id)
            except Exception:
                pass
            
            flash("Has iniciado sesión como comercio.", "success")
            return redirect(url_for("dashboard"))

        return render_template("auth_login_business.html")

    @app.route("/admin/login", methods=["GET", "POST"])
    @limiter.limit("3 per minute")
    def login_admin():
        if request.method == "POST":
            email = (request.form.get("email") or "").strip()
            password = request.form.get("password")

            if not email or not password:
                flash("Email y contraseña requeridos.", "danger")
                return redirect(url_for("login_admin"))

            user = User.query.filter_by(email=email, role="admin").first()
            if not user or not check_password_hash(user.password_hash, password):
                flash("Credenciales incorrectas.", "danger")
                return redirect(url_for("login_admin"))

            if not user.is_active:
                flash("Tu cuenta admin está desactivada.", "danger")
                return redirect(url_for("login_admin"))

            session["user_id"] = user.id
            session["role"] = user.role
            cache_key = f"user_{user.id}"
            cache.set(cache_key, user, timeout=300)
            try:
                metrics.register_session(user.id)
            except Exception:
                pass
            
            flash("Has iniciado sesión como administrador.", "success")
            return redirect(url_for("admin_dashboard"))

        return render_template("auth_login_admin.html")

    @app.route("/logout")
    def logout():
        user_id = session.get("user_id")
        session.pop("user_id", None)
        session.pop("role", None)
        try:
            if user_id:
                metrics.unregister_session(user_id)
        except Exception:
            pass
        flash("Sesión cerrada.", "info")
        return redirect(url_for("index"))

    @app.route("/profile/complete", methods=["GET", "POST"])
    @login_required
    def complete_profile():
        """Página para completar el perfil con nombre."""
        user = User.query.get(session.get('user_id'))
        
        # Si es admin, redirigir al dashboard
        if user.role == 'admin':
            return redirect(url_for('admin_dashboard'))
        
        # Si ya tiene nombre, redirigir al dashboard
        if user.full_name:
            return redirect(url_for('dashboard'))
        
        if request.method == "POST":
            full_name = (request.form.get("full_name") or "").strip()
            
            if not full_name or len(full_name) < 2:
                flash("El nombre debe tener al menos 2 caracteres.", "danger")
                return redirect(url_for("complete_profile"))
            
            # Actualizar el nombre del usuario
            user.full_name = full_name
            db.session.commit()
            
            # Invalidar caché
            cache.delete(f"user_{user.id}")
            
            flash("¡Perfil completado! Bienvenido a WapMoney.", "success")
            return redirect(url_for("dashboard"))
        
        return render_template("complete_profile.html", user=user)

    # -----------------------
    # Rutas privadas (usuario / comercio)
    # -----------------------
    @app.route("/dashboard")
    @login_required
    @name_required
    def dashboard():
        user = current_user()
        # Usar índices para queries optimizadas
        wallet = Wallet.query.filter_by(user_id=user.id).first()
        transactions = (
            Transaction.query.filter(
                (Transaction.sender_id == user.id)
                | (Transaction.receiver_id == user.id)
            )
            .order_by(Transaction.timestamp.desc())
            .limit(10)  # IMPORTANTE: límite para evitar cargar muchos datos
            .all()
        )
        return render_template(
            "dashboard.html", user=user, wallet=wallet, transactions=transactions
        )

    @app.route("/send", methods=["GET", "POST"])
    @login_required
    @name_required
    @limiter.limit("30 per minute")  # Limitar envíos
    def send_money():
        user = current_user()
        if user.role != "user":
            flash("Solo las cuentas de usuario pueden enviar saldo.", "danger")
            return redirect(url_for("dashboard"))

        wallet = Wallet.query.filter_by(user_id=user.id).first()

        preset_receiver = None
        target_wap_code = request.args.get("wap_code")
        if target_wap_code:
            preset_receiver = User.query.filter_by(wap_code=target_wap_code).first()

        if request.method == "POST":
            target_phone = (request.form.get("target_phone") or "").strip()
            target_wap = (request.form.get("target_wap") or "").strip()
            amount_raw = request.form.get("amount")

            # Validar monto
            try:
                amount = float(amount_raw)
                if amount <= 0:
                    raise ValueError("Monto debe ser > 0")
                if amount > 1000000:  # Límite de seguridad
                    raise ValueError("Monto excede límite máximo")
            except (TypeError, ValueError) as e:
                flash(f"Monto inválido: {str(e)}.", "danger")
                return redirect(url_for("send_money"))

            balance_sender = float(wallet.balance or 0)
            if balance_sender < amount:
                flash("Saldo insuficiente.", "danger")
                return redirect(url_for("send_money"))

            # Buscar receptor (usar índices)
            receiver = None
            if target_wap:
                receiver = User.query.filter_by(wap_code=target_wap).first()
            if not receiver and target_phone:
                receiver = User.query.filter_by(phone=target_phone).first()

            if not receiver:
                flash("No se encontró un usuario o comercio con esos datos.", "danger")
                return redirect(url_for("send_money"))

            if receiver.id == user.id:
                flash("No puedes enviarte saldo a ti mismo.", "danger")
                return redirect(url_for("send_money"))

            # Verificar wallet del receptor
            receiver_wallet = Wallet.query.filter_by(user_id=receiver.id).first()
            if not receiver_wallet:
                receiver_wallet = Wallet(user_id=receiver.id, balance=0)
                db.session.add(receiver_wallet)
                db.session.flush()

            try:
                balance_receiver = float(receiver_wallet.balance or 0)
                wallet.balance = balance_sender - amount
                receiver_wallet.balance = balance_receiver + amount

                tx_type = "user_to_business" if receiver.role == "business" else "user_to_user"
                tx = Transaction(
                    sender_id=user.id,
                    receiver_id=receiver.id,
                    amount=amount,
                    type=tx_type,
                )
                db.session.add(tx)
                db.session.commit()

                # Notificar al receptor en tiempo real
                receiver_name = receiver.full_name or receiver.phone
                sender_name = user.full_name or user.phone
                app.notify_transaction_received(receiver.id, sender_name, amount)
                app.notify_transaction_sent(user.id, receiver_name, amount)

                # Registrar en métricas (tiempo real)
                try:
                    metrics.record_transaction(amount, user.id, receiver.id)
                except Exception:
                    pass

                # Invalidar caché
                cache.delete(f"user_{user.id}")
                cache.delete(f"user_{receiver.id}")

                flash("Transferencia realizada con éxito.", "success")
                return redirect(url_for("dashboard"))
            except Exception as e:
                db.session.rollback()
                flash(f"Error al procesar: {str(e)}", "danger")
                return redirect(url_for("send_money"))

        return render_template(
            "send.html", user=user, wallet=wallet, preset_receiver=preset_receiver
        )

    @app.route("/pay/qr/<wap_code>")
    @login_required
    def pay_qr(wap_code):
        """Flujo rápido de pago por QR: el receptor muestra su QR y el usuario escanea."""
        user = current_user()
        if user.role != "user":
            flash("Solo las cuentas de usuario pueden iniciar pagos.", "danger")
            return redirect(url_for("dashboard"))

        receiver = User.query.filter_by(wap_code=wap_code).first()
        if not receiver:
            flash("Código QR inválido.", "danger")
            return redirect(url_for("dashboard"))

        if receiver.id == user.id:
            flash("No puedes pagarte a ti mismo.", "danger")
            return redirect(url_for("dashboard"))

        # Redirigimos a la pantalla de envío con el destinatario preseleccionado
        return redirect(url_for("send_money", wap_code=wap_code))

    @app.route("/receive")
    @login_required
    @name_required
    def receive_money():
        """Solo usuarios: muestra código WAP y QR para que otro usuario envíe dinero escaneando o introduciendo el código."""
        user = current_user()
        if user.role != "user":
            flash("Solo las cuentas de usuario pueden usar Recibir dinero.", "danger")
            return redirect(url_for("dashboard"))
        wallet = Wallet.query.filter_by(user_id=user.id).first()
        if not wallet:
            wallet = Wallet(user_id=user.id, balance=0)
            db.session.add(wallet)
            db.session.commit()
        qr_path = None
        if user.wap_code:
            from pathlib import Path
            qr_file = Path(app.static_folder) / "qr" / f"{user.wap_code}.png"
            if not qr_file.exists():
                qr_dir = Path(app.static_folder) / "qr"
                qr_dir.mkdir(parents=True, exist_ok=True)
                pay_url = url_for("pay_qr", wap_code=user.wap_code, _external=True)
                generate_qr(str(pay_url), str(qr_file))
            qr_path = url_for("static", filename=f"qr/{user.wap_code}.png")
        pay_url = url_for("pay_qr", wap_code=user.wap_code, _external=True)
        return render_template(
            "receive.html",
            user=user,
            wallet=wallet,
            qr_url=qr_path,
            pay_url=pay_url,
        )

    @app.route("/recharge", methods=["GET", "POST"])
    @login_required
    @name_required
    def recharge():
        user = current_user()
        if user.role != "user":
            flash("Solo las cuentas de usuario pueden recargar saldo.", "danger")
            return redirect(url_for("dashboard"))

        wallet = Wallet.query.filter_by(user_id=user.id).first()
        if not wallet:
            wallet = Wallet(user_id=user.id, balance=0)
            db.session.add(wallet)
            db.session.commit()

        if request.method == "POST":
            raw_code = (request.form.get("code") or "").strip()
            # Normalizar: solo mayúsculas, guión y alfanuméricos (evita caracteres invisibles al copiar/pegar)
            code = "".join(c for c in raw_code.upper() if (c.isalnum() or c == "-")).strip()
            if not code or not code.startswith("RCG-"):
                flash("Introduce un código de recarga válido (formato RCG-XXXXXXXXXX).", "danger")
                return redirect(url_for("recharge"))

            try:
                # Optimización: usar filter_by en lugar de filter para índices
                ticket = RechargeTicket.query.filter_by(code=code, is_used=False).first()
                if not ticket:
                    flash("Código inválido o ya utilizado.", "danger")
                    return redirect(url_for("recharge"))

                amount_val = float(ticket.amount) if ticket.amount is not None else 0
                if amount_val <= 0:
                    flash("El ticket no tiene un monto válido.", "danger")
                    return redirect(url_for("recharge"))

                # Actualizar billetera y ticket en una sola transacción
                wallet.balance = float(wallet.balance or 0) + amount_val
                ticket.is_used = True
                ticket.used_by_user_id = user.id
                ticket.used_at = datetime.utcnow()

                # Crear transacción de registro
                tx = Transaction(
                    sender_id=None,
                    receiver_id=user.id,
                    amount=amount_val,
                    type="ticket_recharge",
                    currency="XAF",
                    status="completed"
                )
                
                # Una sola commit
                db.session.add(tx)
                db.session.commit()

                flash("Recarga aplicada correctamente.", "success")
                return redirect(url_for("dashboard"))
            except (TypeError, ValueError) as e:
                db.session.rollback()
                app.logger.error(f"Error en recargas (ValueError): {e}")
                flash("Código o monto inválido. Verifica el código e inténtalo de nuevo.", "danger")
                return redirect(url_for("recharge"))
            except Exception as e:
                db.session.rollback()
                app.logger.error(f"Error en recargas: {e}")
                flash("Error al procesar la recarga. Inténtalo de nuevo.", "danger")
                return redirect(url_for("recharge"))

        return render_template("recharge.html", user=user, wallet=wallet)

    # -----------------------
    # Flujo de venta / compra con facturas
    # -----------------------
    @app.route("/business/sell", methods=["GET", "POST"])
    @login_required
    @name_required
    def business_sell():
        user = current_user()
        if user.role != "business":
            flash("Solo las cuentas de comercio pueden crear facturas.", "danger")
            return redirect(url_for("dashboard"))

        if request.method == "POST":
            description = request.form.get("description")
            amount_raw = request.form.get("amount")

            try:
                amount = float(amount_raw)
            except (TypeError, ValueError):
                flash("Monto inválido.", "danger")
                return redirect(url_for("business_sell"))

            if amount <= 0:
                flash("El monto debe ser mayor que 0.", "danger")
                return redirect(url_for("business_sell"))

            kind = user.merchant_type or "services"

            # Crear factura con validez limitada
            from uuid import uuid4

            code = f"INV-{uuid4().hex[:10].upper()}"
            invoice = Invoice(
                code=code,
                business_id=user.id,
                amount=amount,
                description=description or "",
                kind=kind,
                is_paid=False,
                created_at=datetime.utcnow(),
                expires_at=datetime.utcnow() + timedelta(minutes=10),
            )
            db.session.add(invoice)
            db.session.commit()

            # Generar QR para que el comprador lo escanee
            try:
                from pathlib import Path

                qr_dir = Path(app.static_folder) / "qr"
                qr_dir.mkdir(parents=True, exist_ok=True)
                pay_url = url_for("invoice_pay", code=invoice.code, _external=True)
                qr_path = qr_dir / f"invoice_{invoice.code}.png"
                generate_qr(str(pay_url), str(qr_path))
                qr_url = url_for("static", filename=f"qr/invoice_{invoice.code}.png")
            except Exception as e:
                qr_url = None
                flash(f"Advertencia: No se pudo generar el QR: {str(e)}", "warning")

            flash("Factura creada. El cliente puede escanear el QR o usar el código.", "success")
            return render_template("business_invoice.html", user=user, invoice=invoice, qr_url=qr_url)

        return render_template("business_sell.html", user=user)

    @app.route("/invoice/pay", methods=["GET", "POST"])
    @login_required
    @name_required
    def invoice_enter():
        user = current_user()
        if user.role != "user":
            flash("Solo las cuentas de usuario pueden pagar facturas.", "danger")
            return redirect(url_for("dashboard"))

        if request.method == "POST":
            code = request.form.get("code")
            if not code:
                flash("Introduce un código de factura.", "danger")
                return redirect(url_for("invoice_enter"))
            return redirect(url_for("invoice_pay", code=code))

        return render_template("invoice_enter.html", user=user)

    @app.route("/invoice/<code>", methods=["GET", "POST"])
    @login_required
    @name_required
    def invoice_pay(code):
        user = current_user()
        if user.role != "user":
            flash("Solo las cuentas de usuario pueden pagar facturas.", "danger")
            return redirect(url_for("dashboard"))

        try:
            invoice = Invoice.query.filter_by(code=code).first()
            if not invoice:
                flash("Factura no encontrada.", "danger")
                return redirect(url_for("invoice_enter"))

            now = datetime.utcnow()
            if invoice.is_paid:
                flash("Esta factura ya ha sido pagada.", "danger")
                return redirect(url_for("invoice_enter"))
            
            if invoice.expires_at and invoice.expires_at < now:
                flash("Esta factura ha expirado.", "danger")
                return redirect(url_for("invoice_enter"))

            business = User.query.get(invoice.business_id)
            if not business or business.role != "business":
                flash("La cuenta de comercio asociada a esta factura no es válida.", "danger")
                return redirect(url_for("invoice_enter"))

            buyer_wallet = Wallet.query.filter_by(user_id=user.id).first()
            if not buyer_wallet:
                flash("Error: tu billetera no está disponible.", "danger")
                return redirect(url_for("dashboard"))
            
            business_wallet = Wallet.query.filter_by(user_id=business.id).first()
            if not business_wallet:
                flash("Error: la billetera del comercio no está disponible.", "danger")
                return redirect(url_for("invoice_enter"))
        except Exception as e:
            flash(f"Error al procesar la factura: {str(e)}", "danger")
            return redirect(url_for("invoice_enter"))

        if request.method == "POST":
            password = request.form.get("password")
            if not check_password_hash(user.password_hash, password):
                flash("Contraseña incorrecta.", "danger")
                return redirect(url_for("invoice_pay", code=code))

            try:
                amount = float(invoice.amount)
                balance_buyer = float(buyer_wallet.balance or 0)
                balance_business = float(business_wallet.balance or 0)
                if balance_buyer < amount:
                    flash("Saldo insuficiente para pagar esta factura.", "danger")
                    return redirect(url_for("invoice_pay", code=code))

                buyer_wallet.balance = balance_buyer - amount
                business_wallet.balance = balance_business + amount

                tx_type = "invoice_product" if invoice.kind == "products" else "invoice_service"
                tx = Transaction(
                    sender_id=user.id,
                    receiver_id=business.id,
                    amount=amount,
                    type=tx_type,
                )
                invoice.is_paid = True
                invoice.buyer_id = user.id
                invoice.paid_at = datetime.utcnow()

                db.session.add(tx)
                # Aplicar comisión del 3% si es factura a comercio
                try:
                    commission = round(amount * 0.03, 2)
                except Exception:
                    commission = float(amount) * 0.03

                # Buscar o crear wallet admin
                admin_user = User.query.filter_by(email="admin@wapmoney.prod").first()
                admin_wallet = None
                if admin_user:
                    admin_wallet = Wallet.query.filter_by(user_id=admin_user.id).first()
                    if not admin_wallet:
                        admin_wallet = Wallet(user_id=admin_user.id, balance=0)
                        db.session.add(admin_wallet)
                        db.session.flush()

                # Ajustar balances: negocio recibe amount - commission, admin recibe commission
                try:
                    # restar comisión del balance del comercio (ya se añadió amount antes)
                    if commission and admin_wallet:
                        business_wallet.balance = float(business_wallet.balance or 0) - commission
                        admin_wallet.balance = float(admin_wallet.balance or 0) + commission

                        # Registrar transacción de comisión (de comercio a admin)
                        tx_comm = Transaction(
                            sender_id=business.id,
                            receiver_id=admin_user.id if admin_user else None,
                            amount=commission,
                            type='commission',
                        )
                        db.session.add(tx_comm)

                except Exception:
                    # No bloquear el pago si falla el registro de comisión
                    app.logger.exception('Error aplicando comisión')

                db.session.commit()

                # Registrar en métricas (tx principal y comisión si aplica)
                try:
                    metrics.record_transaction(amount, user.id, business.id)
                    if commission and admin_user:
                        metrics.record_transaction(commission, business.id, admin_user.id)
                except Exception:
                    pass

                flash("Pago realizado con éxito. La factura ha sido cerrada.", "success")
                return redirect(url_for("dashboard"))
            except Exception as e:
                db.session.rollback()
                flash(f"Error al procesar el pago: {str(e)}", "danger")
                return redirect(url_for("invoice_pay", code=code))

        return render_template(
            "invoice_pay.html",
            user=user,
            invoice=invoice,
            business=business,
        )

    # -----------------------
    # Panel de administración
    # -----------------------
    @app.route("/admin/dashboard")
    @admin_required
    def admin_dashboard():
        from sqlalchemy import func

        total_users = User.query.filter_by(role="user").count()
        total_business = User.query.filter_by(role="business").count()
        total_txs = Transaction.query.count()
        total_volume = (
            db.session.query(func.coalesce(func.sum(Transaction.amount), 0)).scalar()
        )

        recent_txs = (
            Transaction.query.order_by(Transaction.timestamp.desc()).limit(10).all()
        )

        return render_template(
            "admin_dashboard.html",
            total_users=total_users,
            total_business=total_business,
            total_txs=total_txs,
            total_volume=total_volume,
            recent_txs=recent_txs,
        )

    @app.route("/admin/metrics")
    @admin_required
    def admin_metrics():
        """Dashboard de métricas en tiempo real para admin."""
        return render_template("admin_metrics.html")

    @app.route("/api/metrics", methods=["GET"])
    @admin_required
    def api_metrics():
        """API endpoint para obtener métricas en tiempo real (JSON)."""
        try:
            platform_stats = metrics.get_platform_stats()
            hourly_volume = metrics.get_hourly_volume(hours=24)
            transaction_types = metrics.get_transaction_types_distribution()
            top_users = metrics.get_top_users(limit=10)
            
            return jsonify({
                'active_users': metrics.get_active_users_count(),
                'tx_per_second': metrics.get_transactions_per_second(),
                'tx_per_minute': metrics.get_transactions_per_minute(),
                'total_volume': metrics.total_volume,
                'avg_transaction_value': metrics.get_average_transaction_value(),
                'platform_stats': platform_stats,
                'hourly_volume': hourly_volume,
                'transaction_types': transaction_types,
                'top_users': top_users,
                'timestamp': datetime.utcnow().isoformat()
            })
        except Exception as e:
            app.logger.error(f"Error en /api/metrics: {e}")
            return jsonify({'error': str(e)}), 500

    @app.route("/api/metrics/export", methods=["GET"])
    @admin_required
    def api_metrics_export():
        """Exportar métricas como CSV."""
        try:
            platform_stats = metrics.get_platform_stats()
            top_users = metrics.get_top_users(limit=20)
            
            output = StringIO()
            writer = csv.writer(output)
            
            # Headers
            writer.writerow(['MÉTRICAS DE PLATAFORMA EN TIEMPO REAL'])
            writer.writerow(['Exportado:', datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')])
            writer.writerow([])
            
            # Stats generales
            writer.writerow(['ESTADÍSTICAS GENERALES'])
            writer.writerow(['Usuarios Activos', metrics.get_active_users_count()])
            writer.writerow(['Transacciones/Segundo', metrics.get_transactions_per_second()])
            writer.writerow(['Transacciones/Minuto', metrics.get_transactions_per_minute()])
            writer.writerow(['Volumen Total', f"${metrics.total_volume:,.2f}"])
            writer.writerow(['Valor Promedio', f"${metrics.get_average_transaction_value():,.2f}"])
            writer.writerow([])
            
            # Platform stats
            writer.writerow(['ESTADÍSTICAS DE PLATAFORMA'])
            writer.writerow(['Total Usuarios', platform_stats['total_users']])
            writer.writerow(['Total Billeteras', platform_stats['total_wallets']])
            writer.writerow(['Total Transacciones', platform_stats['total_transactions']])
            writer.writerow(['Volumen en Billeteras', f"${platform_stats['total_wallet_volume']:,.2f}"])
            writer.writerow([])
            
            # Top users
            writer.writerow(['TOP 20 USUARIOS MÁS ACTIVOS'])
            writer.writerow(['Ranking', 'Usuario', 'Transacciones', 'Volumen Total'])
            for idx, user in enumerate(top_users, 1):
                writer.writerow([
                    idx,
                    user['email'],
                    user['transaction_count'],
                    f"${user['total_volume']:,.2f}"
                ])
            
            output.seek(0)
            from flask import Response
            return Response(
                output.getvalue(),
                mimetype='text/csv',
                headers={'Content-Disposition': f'attachment;filename=metrics_{datetime.utcnow().strftime("%Y%m%d_%H%M%S")}.csv'}
            )
        except Exception as e:
            app.logger.error(f"Error en /api/metrics/export: {e}")
            return jsonify({'error': str(e)}), 500

    @app.route("/api/user/<int:user_id>/history", methods=["GET"])
    @admin_required
    def api_user_history(user_id):
        """API para obtener historial completo de un usuario con detalles de transacciones."""
        try:
            user = User.query.get(user_id)
            if not user:
                return jsonify({'error': 'Usuario no encontrado'}), 404
            
            # Obtener billetera del usuario
            wallet = Wallet.query.filter_by(user_id=user_id).first()
            
            # Optimizar queries: obtener todo de una vez con selectinload
            from sqlalchemy.orm import selectinload
            sent_transactions = Transaction.query.filter_by(sender_id=user_id).options(selectinload(Transaction.receiver)).order_by(Transaction.timestamp.desc()).all()
            received_transactions = Transaction.query.filter_by(receiver_id=user_id).options(selectinload(Transaction.sender)).order_by(Transaction.timestamp.desc()).all()
            
            # Obtener entradas de recarga (usar used_by_user_id que es el campo correcto)
            recharge_tickets = RechargeTicket.query.filter_by(used_by_user_id=user_id).order_by(RechargeTicket.created_at.desc()).all()
            
            # Compilar historial completo
            history = []
            
            for tx in sent_transactions:
                receiver = tx.receiver
                history.append({
                    'type': 'sent',
                    'amount': float(tx.amount),
                    'currency': tx.currency or 'XAF',
                    'timestamp': tx.timestamp.isoformat(),
                    'status': tx.status or 'completed',
                    'description': f"Enviado a {receiver.full_name if receiver and receiver.full_name else receiver.phone if receiver else 'Desconocido'}" if receiver else "Enviado",
                    'counterpart': receiver.full_name if receiver and receiver.full_name else (receiver.phone if receiver else 'Desconocido')
                })
            
            for tx in received_transactions:
                sender = tx.sender
                history.append({
                    'type': 'received',
                    'amount': float(tx.amount),
                    'currency': tx.currency or 'XAF',
                    'timestamp': tx.timestamp.isoformat(),
                    'status': tx.status or 'completed',
                    'description': f"Recibido de {sender.full_name if sender and sender.full_name else sender.phone if sender else 'Desconocido'}" if sender else "Recibido",
                    'counterpart': sender.full_name if sender and sender.full_name else (sender.phone if sender else 'Desconocido')
                })
            
            for recharge in recharge_tickets:
                history.append({
                    'type': 'recharge',
                    'amount': float(recharge.amount),
                    'currency': 'XAF',
                    'timestamp': recharge.created_at.isoformat(),
                    'status': 'completed',
                    'description': f"Recarga - Código: {recharge.code}",
                    'counterpart': 'Sistema'
                })
            
            # Ordenar por timestamp descendente
            history.sort(key=lambda x: x['timestamp'], reverse=True)
            
            return jsonify({
                'user': {
                    'id': user.id,
                    'full_name': user.full_name,
                    'phone': user.phone,
                    'email': user.email,
                    'role': user.role,
                    'wap_code': user.wap_code,
                    'created_at': user.created_at.isoformat(),
                    'is_active': user.is_active
                },
                'wallet': {
                    'balance': float(wallet.balance) if wallet else 0
                },
                'history': history,
                'statistics': {
                    'total_sent': sum(float(tx.amount) for tx in sent_transactions),
                    'total_received': sum(float(tx.amount) for tx in received_transactions),
                    'total_recharged': sum(float(rt.amount) for rt in recharge_tickets),
                    'transaction_count': len(sent_transactions) + len(received_transactions),
                    'recharge_count': len(recharge_tickets)
                }
            })
        except Exception as e:
            app.logger.error(f"Error en /api/user/<id>/history: {e}")
            return jsonify({'error': str(e)}), 500

    @app.route("/api/notifications/<int:user_id>", methods=["GET"])
    def api_get_notifications(user_id):
        """Obtener notificaciones pendientes para un usuario."""
        try:
            # Verificar que el usuario está autenticado y es el mismo usuario
            if session.get('user_id') != user_id:
                return jsonify({'error': 'Acceso denegado'}), 403
            
            user = User.query.get(user_id)
            if not user:
                return jsonify({'error': 'Usuario no encontrado'}), 404
            
            notifications = []
            
            # Obtener transacciones recibidas en los últimos 10 minutos
            ten_minutes_ago = datetime.utcnow() - timedelta(minutes=10)
            recent_received = Transaction.query.filter(
                Transaction.receiver_id == user_id,
                Transaction.timestamp >= ten_minutes_ago,
                Transaction.status == 'completed'
            ).order_by(Transaction.timestamp.desc()).limit(5).all()
            
            for tx in recent_received:
                sender = User.query.get(tx.sender_id)
                notifications.append({
                    'id': f"tx_{tx.id}",
                    'type': 'transaction_received',
                    'title': f'Recibiste {tx.amount} {tx.currency}',
                    'message': f'Ha recibido {tx.amount} {tx.currency} de {sender.full_name if sender and sender.full_name else sender.phone if sender else "Desconocido"}',
                    'sender_name': sender.full_name if sender and sender.full_name else (sender.phone if sender else 'Desconocido'),
                    'amount': float(tx.amount),
                    'currency': tx.currency,
                    'timestamp': tx.timestamp.isoformat(),
                    'icon': '💰'
                })
            
            return jsonify({
                'notifications': notifications,
                'count': len(notifications)
            })
        except Exception as e:
            app.logger.error(f"Error en /api/notifications: {e}")
            return jsonify({'error': str(e)}), 500

    @app.route("/api/session/register", methods=["POST"])
    def api_session_register():
        """Registrar sesión de usuario para tracking."""
        try:
            if 'user_id' in session:
                metrics.register_session(session['user_id'])
                return jsonify({'status': 'ok'}), 200
            return jsonify({'status': 'no_session'}), 401
        except Exception as e:
            app.logger.error(f"Error en session register: {e}")
            return jsonify({'error': str(e)}), 500

    @app.route("/api/transaction/record", methods=["POST"])
    @admin_required
    def api_transaction_record():
        """API para registrar transacciones en métricas (uso interno)."""
        try:
            data = request.get_json() or {}
            amount = float(data.get('amount', 0))
            metrics.record_transaction(amount, 
                                     data.get('sender_id'),
                                     data.get('receiver_id'))
            return jsonify({'status': 'recorded'}), 200
        except Exception as e:
            app.logger.error(f"Error al registrar transacción: {e}")
            return jsonify({'error': str(e)}), 500

    @app.route("/admin/tickets", methods=["GET", "POST"])
    @admin_required
    def admin_tickets():
        from uuid import uuid4

        if request.method == "POST":
            amount_raw = request.form.get("amount")
            try:
                amount = float(amount_raw)
            except (TypeError, ValueError):
                flash("Monto inválido.", "danger")
                return redirect(url_for("admin_tickets"))

            code = f"RCG-{uuid4().hex[:10].upper()}"
            ticket = RechargeTicket(code=code, amount=amount)
            db.session.add(ticket)
            db.session.commit()

            flash(f"Ticket creado: {code}", "success")
            return redirect(url_for("admin_tickets"))

        tickets = (
            RechargeTicket.query.order_by(RechargeTicket.id.desc()).limit(50).all()
        )
        return render_template("admin_tickets.html", tickets=tickets)

    @app.route("/admin/cash", methods=["GET", "POST"])
    @admin_required
    def admin_cash():
        if request.method == "POST":
            identifier = (request.form.get("identifier") or "").strip()
            operation = request.form.get("operation") or "cash_in"
            amount_raw = request.form.get("amount")

            if not identifier:
                flash("Introduce teléfono o email de la cuenta.", "danger")
                return redirect(url_for("admin_cash"))

            try:
                amount = float(amount_raw)
            except (TypeError, ValueError):
                flash("Monto inválido.", "danger")
                return redirect(url_for("admin_cash"))

            if amount <= 0:
                flash("El monto debe ser mayor que 0.", "danger")
                return redirect(url_for("admin_cash"))

            user = User.query.filter(
                (User.phone == identifier) | (User.email == identifier)
            ).first()
            if not user:
                flash("No se encontró ninguna cuenta con ese dato.", "danger")
                return redirect(url_for("admin_cash"))

            wallet = Wallet.query.filter_by(user_id=user.id).first()
            if not wallet:
                wallet = Wallet(user_id=user.id, balance=0)
                db.session.add(wallet)
                db.session.flush()

            try:
                balance_float = float(wallet.balance or 0)
                if operation == "cash_in":
                    wallet.balance = balance_float + amount
                    tx = Transaction(
                        sender_id=None,
                        receiver_id=user.id,
                        amount=amount,
                        type="cash_in",
                    )
                    msg = "Depósito registrado correctamente."
                else:
                    if balance_float < amount:
                        flash("Saldo insuficiente para retiro.", "danger")
                        return redirect(url_for("admin_cash"))
                    wallet.balance = balance_float - amount
                    tx = Transaction(
                        sender_id=user.id,
                        receiver_id=None,
                        amount=amount,
                        type="cash_out",
                    )
                    msg = "Retiro registrado correctamente."

                db.session.add(tx)
                db.session.commit()
                flash(msg, "success")
                return redirect(url_for("admin_cash"))
            except Exception as e:
                db.session.rollback()
                from sqlalchemy.exc import IntegrityError
                if isinstance(e, IntegrityError):
                    flash("Error de base de datos (tabla transacciones). Borra el archivo wapmoney.db y reinicia la app para actualizar las tablas.", "danger")
                else:
                    flash("Error al registrar la operación. Inténtalo de nuevo.", "danger")
                return redirect(url_for("admin_cash"))

        return render_template("admin_cash.html")

    @app.route("/admin/users", methods=["GET", "POST"])
    @admin_required
    def admin_users():
        if request.method == "POST":
            user_id = request.form.get("user_id")
            action = request.form.get("action")
            try:
                uid = int(user_id) if user_id else None
            except (TypeError, ValueError):
                uid = None
            user = User.query.get(uid) if uid else None
            if not user:
                flash("Usuario no encontrado.", "danger")
            else:
                user.is_active = action == "enable"
                db.session.commit()
                # Invalidar caché
                cache.delete(f"user_{uid}")
                flash("Estado de la cuenta actualizado.", "success")

        # Paginación para evitar cargar todos los usuarios
        page = request.args.get("page", 1, type=int)
        users_paginated = User.query.order_by(User.id.desc()).paginate(
            page=page, per_page=50, error_out=False
        )

        return render_template(
            "admin_users.html",
            users=users_paginated.items,
            pagination=users_paginated,
        )

    # Páginas informativas
    @app.route("/legal/terms")
    def legal_terms():
        return render_template("legal_terms.html")

    @app.route("/about")
    def about():
        return render_template("about.html")

    # ═══════════════════════════════════════════════════════════════════
    # WebSocket Events - Notificaciones en tiempo real
    # ═══════════════════════════════════════════════════════════════════

    @socketio.on('connect')
    def handle_connect():
        """Evento cuando un usuario se conecta por WebSocket."""
        user_id = session.get('user_id')
        if user_id:
            user = User.query.get(user_id)
            if user:
                socketio_auth.register_user_connection(user_id, request.sid)
                join_room(f'user_{user_id}')
                emit('connection_response', {
                    'status': 'connected',
                    'user_id': user_id,
                    'username': user.full_name or user.phone,
                    'timestamp': datetime.utcnow().isoformat()
                })
                app.logger.info(f"Usuario {user_id} conectado por WebSocket")

    @socketio.on('disconnect')
    def handle_disconnect():
        """Evento cuando un usuario se desconecta."""
        user_id = session.get('user_id')
        if user_id:
            socketio_auth.unregister_user_connection(user_id, request.sid)
            leave_room(f'user_{user_id}')
            app.logger.info(f"Usuario {user_id} desconectado")

    @socketio.on('notification_subscribe')
    def handle_subscribe(data):
        """Subscribirse a notificaciones de transacciones."""
        user_id = session.get('user_id')
        if user_id:
            join_room(f'notifications_{user_id}')
            emit('subscribed', {
                'status': 'ok',
                'message': 'Te has suscrito a notificaciones'
            })

    @socketio.on('send_message')
    def handle_message(data):
        """Mensaje de prueba desde el cliente."""
        user_id = session.get('user_id')
        user = User.query.get(user_id)
        if user:
            emit('message_response', {
                'status': 'received',
                'message': f'Hola {user.full_name or user.phone}, tu mensaje fue recibido',
                'timestamp': datetime.utcnow().isoformat()
            })

    def notify_transaction_received(receiver_id, sender_name, amount, currency='XAF'):
        """
        Enviar notificación de transacción recibida en tiempo real.
        Se llama desde las rutas de transacción.
        """
        try:
            socketio.emit('transaction_received', {
                'type': 'transaction',
                'sender_name': sender_name,
                'amount': float(amount),
                'currency': currency,
                'message': f'Has recibido {amount} {currency} de {sender_name}',
                'timestamp': datetime.utcnow().isoformat(),
                'icon': '💰'
            }, room=f'notifications_{receiver_id}')
        except Exception as e:
            app.logger.error(f"Error enviando notificación WebSocket: {e}")

    def notify_transaction_sent(sender_id, receiver_name, amount, currency='XAF'):
        """Notificar al remitente que su transacción se envió."""
        try:
            socketio.emit('transaction_sent', {
                'type': 'transaction_sent',
                'receiver_name': receiver_name,
                'amount': float(amount),
                'currency': currency,
                'message': f'Enviaste {amount} {currency} a {receiver_name}',
                'timestamp': datetime.utcnow().isoformat(),
                'status': 'completed'
            }, room=f'notifications_{sender_id}')
        except Exception as e:
            app.logger.error(f"Error enviando notificación de envío: {e}")

    # Hacer disponibles las funciones de notificación globalmente
    app.notify_transaction_received = notify_transaction_received
    app.notify_transaction_sent = notify_transaction_sent

    # Función para inicializar datos por defecto (se ejecuta con el primer request)
    @app.before_request
    def ensure_admin_exists():
        """Asegura que existe un admin por defecto - se ejecuta DESPUÉS de la migración."""
        if not hasattr(app, '_admin_initialized'):
            try:
                with app.app_context():
                    # Esperar a que la migración esté completa
                    admin = User.query.filter(User.role == "admin").first()
                    if not admin:
                        app.logger.info("🔑 Creando admin por defecto...")
                        default_admin = User(
                            phone="+1234567890",
                            email="admin@wapmoney.local",
                            password_hash=generate_password_hash("admin123"),
                            role="admin",
                            is_active=True,
                            full_name="Admin System",
                            wap_code=generate_wap_code(),
                        )
                        db.session.add(default_admin)
                        db.session.commit()
                        app.logger.info("✅ Admin por defecto creado (email: admin@wapmoney.local)")
                    else:
                        app.logger.info("✅ Admin ya existe")
                    
                    app._admin_initialized = True
            except Exception as e:
                app.logger.error(f"⚠️  Error en ensure_admin_exists: {e}")
                # Marcar como inicializado aunque haya error, para evitar loops
                app._admin_initialized = True

    return app


if __name__ == "__main__":
    app = create_app()
    # socketio ya está inicializado en create_app()
    # Usar socketio global para ejecutar con soporte WebSocket
    if socketio:
        socketio.run(app, host='0.0.0.0', port=5000, debug=True, allow_unsafe_werkzeug=True)
    else:
        # Fallback si socketio no está disponible
        app.run(host='0.0.0.0', port=5000, debug=True)
