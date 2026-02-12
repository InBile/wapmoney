#!/usr/bin/env python
"""
Script de inicialización de base de datos para Render.
Maneja migraciones automáticas y creación de estructura.
Ejecutar antes de iniciar la aplicación.
"""

import os
import sys
from pathlib import Path

# Agregar directorio wapmoney al path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'wapmoney'))

from config import DevConfig
from models import db
from models.user import User
from werkzeug.security import generate_password_hash
from utils.code_generator import generate_wap_code


def init_database():
    """Inicializa la base de datos con migraciones automáticas."""
    from app import create_app
    
    app = create_app()
    
    with app.app_context():
        try:
            print("🔧 Iniciando proceso de migración de base de datos...")
            
            # Crear todas las tablas si no existen
            db.create_all()
            print("✅ Tablas de base de datos verificadas/creadas")
            
            # Verificar y agregar la columna full_name si falta
            from sqlalchemy import inspect, text
            inspector = inspect(db.engine)
            
            if 'user' in inspector.get_table_names():
                columns = [col['name'] for col in inspector.get_columns('user')]
                
                if 'full_name' not in columns:
                    print("⚠️  Columna 'full_name' no existe, agregándola...")
                    with db.engine.connect() as connection:
                        connection.execute(text('ALTER TABLE "user" ADD COLUMN full_name VARCHAR(120) DEFAULT NULL'))
                        connection.commit()
                    print("✅ Columna 'full_name' agregada exitosamente")
                else:
                    print("✅ Columna 'full_name' ya existe")
            
            # Crear admin por defecto si no existe
            admin_exists = User.query.filter_by(role="admin").first()
            
            if not admin_exists:
                print("🔑 Creando usuario admin por defecto...")
                default_admin = User(
                    phone="+1234567890",
                    email="admin@wapmoney.local",
                    password_hash=generate_password_hash("admin123"),
                    role="admin",
                    is_active=True,
                    wap_code=generate_wap_code(),
                    full_name="Admin System"  # Agregar full_name al admin
                )
                db.session.add(default_admin)
                db.session.commit()
                print("✅ Admin por defecto creado (email: admin@wapmoney.local, password: admin123)")
            else:
                print("✅ Usuario admin ya existe")
            
            print("\n✅ Migración completada exitosamente\n")
            return True
            
        except Exception as e:
            print(f"\n❌ Error en migración: {e}\n", file=sys.stderr)
            return False


if __name__ == "__main__":
    success = init_database()
    sys.exit(0 if success else 1)
