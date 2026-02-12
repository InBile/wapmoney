"""
Arranque con HTTPS para que la cámara (getUserMedia) funcione al acceder
por IP desde el móvil. Chrome solo permite cámara en contexto seguro (HTTPS o localhost).

Uso: python run_https.py
Luego abre en el navegador: https://TU_IP:5000 (acepta el aviso de certificado no fiable).
"""
import sys

def main():
    try:
        import OpenSSL
    except ImportError:
        print("Instala pyopenssl: pip install pyopenssl")
        sys.exit(1)

    from app import create_app
    from models import db
    from models.user import User
    from werkzeug.security import generate_password_hash

    app = create_app()
    with app.app_context():
        db.create_all()
        if not User.query.filter_by(role="admin").first():
            admin = User(
                email="admin@wapmoney.local",
                password_hash=generate_password_hash("admin123"),
                role="admin",
                is_active=True,
            )
            db.session.add(admin)
            db.session.commit()

    print("Servidor HTTPS en https://0.0.0.0:5000")
    print("En este PC: https://localhost:5000")
    print("Desde el móvil (misma red): https://TU_IP:5000")
    print("Acepta el aviso de certificado no fiable para que la cámara funcione.")
    app.run(host="0.0.0.0", port=5000, debug=True, ssl_context="adhoc")

if __name__ == "__main__":
    main()
