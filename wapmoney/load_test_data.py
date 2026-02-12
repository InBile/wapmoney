#!/usr/bin/env python
"""
Script de prueba de carga para simular 50,000+ usuarios.
Crea usuarios, transacciones y prueba la estabilidad del sistema.
"""
import os
import sys
import time
import random
from concurrent.futures import ThreadPoolExecutor, as_completed
from werkzeug.security import generate_password_hash
from datetime import datetime, timedelta
from decimal import Decimal

# Agregar el directorio actual al path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app
from models import db
from models.user import User
from models.wallet import Wallet
from models.transaction import Transaction
from models.invoice import Invoice
from models.recharge_ticket import RechargeTicket
from utils.code_generator import generate_wap_code, generate_code
from utils.metrics import metrics


def create_test_users_batch(batch_num, batch_size=100):
    """Crear lote de usuarios de prueba."""
    app = create_app()
    
    with app.app_context():
        users = []
        wallets = []
        
        start_id = batch_num * batch_size
        print(f"  [Lote {batch_num}] Creando usuarios {start_id} a {start_id + batch_size}...")
        
        for i in range(batch_size):
            user_id = start_id + i
            user = User(
                phone=f"+237690{user_id:06d}",
                email=f"user{user_id}@test.local",
                password_hash=generate_password_hash("password123"),
                role=random.choice(["user", "business", "user"]),  # 67% usuarios, 33% comercios
                merchant_type=random.choice(["services", "products"]) if random.random() > 0.67 else None,
                wap_code=generate_wap_code(),
                is_active=True,
            )
            users.append(user)
            
            wallet = Wallet(
                user=user,
                balance=Decimal(random.uniform(1000, 50000)),
            )
            wallets.append(wallet)
        
        try:
            db.session.add_all(users)
            db.session.flush()  # Obtener IDs sin commit
            db.session.add_all(wallets)
            db.session.commit()
            print(f"  ✓ Lote {batch_num} completado ({len(users)} usuarios creados)")
            return len(users)
        except Exception as e:
            db.session.rollback()
            print(f"  ✗ Error en lote {batch_num}: {str(e)}")
            return 0


def create_test_transactions_batch(batch_num, batch_size=50):
    """Crear transacciones de prueba entre usuarios."""
    app = create_app()
    
    with app.app_context():
        print(f"  [Lote TX {batch_num}] Creando transacciones...")
        
        # Obtener usuarios aleatorios
        user_count = User.query.count()
        if user_count < 2:
            print("  ⚠ Necesitas al menos 2 usuarios para crear transacciones")
            return 0
        
        transactions = []
        
        for i in range(batch_size):
            try:
                sender_id = random.randint(1, user_count)
                receiver_id = random.randint(1, user_count)
                
                # Evitar auto-transferencias
                if sender_id == receiver_id:
                    receiver_id = (sender_id % user_count) + 1
                
                amount = Decimal(random.uniform(100, 5000))
                
                tx = Transaction(
                    sender_id=sender_id,
                    receiver_id=receiver_id,
                    amount=amount,
                    type=random.choice([
                        "user_to_user",
                        "user_to_business",
                        "invoice_service",
                        "invoice_product"
                    ]),
                    status="completed",
                )
                transactions.append(tx)
            except Exception as e:
                print(f"    Error creando TX {i}: {str(e)}")
                continue
        
        try:
            # Insertar en lotes para mejor rendimiento
            for i in range(0, len(transactions), 50):
                db.session.add_all(transactions[i:i+50])
            db.session.commit()
            # Registrar en metrics (por lote)
            try:
                for tx in transactions:
                    try:
                        metrics.record_transaction(float(tx.amount), tx.sender_id, tx.receiver_id)
                    except Exception:
                        pass
            except Exception:
                pass
            print(f"  ✓ Lote TX {batch_num} completado ({len(transactions)} transacciones creadas)")
            return len(transactions)
        except Exception as e:
            db.session.rollback()
            print(f"  ✗ Error en lote TX {batch_num}: {str(e)}")
            return 0


def create_test_recharge_tickets(count=1000):
    """Crear tickets de recarga para pruebas."""
    app = create_app()
    
    with app.app_context():
        print(f"\n📝 Creando {count} tickets de recarga...")
        
        tickets = []
        for i in range(count):
            ticket = RechargeTicket(
                code=f"RCG-{generate_code(10)}",
                amount=Decimal(random.choice([500, 1000, 2000, 5000, 10000])),
                is_used=False,
            )
            tickets.append(ticket)
        
        try:
            # Insertar en lotes
            for i in range(0, len(tickets), 100):
                db.session.add_all(tickets[i:i+100])
            db.session.commit()
            print(f"  ✓ {len(tickets)} tickets creados correctamente")
            return len(tickets)
        except Exception as e:
            db.session.rollback()
            print(f"  ✗ Error creando tickets: {str(e)}")
            return 0


def run_performance_tests():
    """Ejecutar pruebas de rendimiento."""
    app = create_app()
    
    with app.app_context():
        print("\n⚡ Ejecutando pruebas de rendimiento...")
        
        # Test 1: Búsqueda de usuario por teléfono
        print("\n  Test 1: Búsqueda por teléfono (1000 queries)...")
        start = time.time()
        for i in range(1000):
            user = User.query.filter_by(phone=f"+237690{random.randint(0, 50000):06d}").first()
        elapsed = time.time() - start
        print(f"    ✓ {elapsed:.2f}s ({1000/elapsed:.0f} queries/seg)")
        
        # Test 2: Búsqueda por wap_code
        print("  Test 2: Búsqueda por WAP code (500 queries)...")
        start = time.time()
        users = User.query.limit(10).all()
        for user in users:
            for _ in range(50):
                u = User.query.filter_by(wap_code=user.wap_code).first()
        elapsed = time.time() - start
        print(f"    ✓ {elapsed:.2f}s (índices optimizados)")
        
        # Test 3: Transacciones por usuario
        print("  Test 3: Listar transacciones (últimas 10 por usuario)...")
        start = time.time()
        users = User.query.limit(100).all()
        for user in users:
            txs = Transaction.query.filter(
                (Transaction.sender_id == user.id) | (Transaction.receiver_id == user.id)
            ).order_by(Transaction.timestamp.desc()).limit(10).all()
        elapsed = time.time() - start
        print(f"    ✓ {elapsed:.2f}s ({100*10} queries, {elapsed/100:.3f}s por usuario)")
        
        # Test 4: Conteos agregados
        print("  Test 4: Agregaciones (count, sum)...")
        start = time.time()
        from sqlalchemy import func
        total_users = User.query.count()
        total_txs = Transaction.query.count()
        total_volume = db.session.query(func.coalesce(func.sum(Transaction.amount), 0)).scalar()
        elapsed = time.time() - start
        print(f"    ✓ {elapsed:.3f}s - {total_users} usuarios, {total_txs} transacciones, volume: {total_volume}")


def main():
    """Función principal."""
    app = create_app()
    
    with app.app_context():
        print("="*60)
        print("  GENERADOR DE DATOS DE PRUEBA - WAPMONEY 50K+ USUARIOS")
        print("="*60)
        
        # Crear tablas
        print("\n📊 Creando estructura de base de datos...")
        db.create_all()
        print("  ✓ Tablas creadas/actualizadas")
        
        # Contar usuarios existentes
        existing_users = User.query.count()
        target_users = 50000
        users_to_create = target_users - existing_users
        
        if existing_users > 0:
            print(f"\n⚠ Ya existen {existing_users} usuarios en la BD")
            response = input(f"¿Continuar y agregar {users_to_create} más? (s/n): ").lower()
            if response != 's':
                print("Operación cancelada")
                return
        
        # Crear usuarios en paralelo
        if users_to_create > 0:
            print(f"\n👥 Creando {users_to_create} usuarios en lotes de 100...")
            start = time.time()
            
            batch_count = users_to_create // 100
            created_users = 0
            
            with ThreadPoolExecutor(max_workers=4) as executor:
                futures = [
                    executor.submit(create_test_users_batch, i, 100)
                    for i in range(batch_count)
                ]
                
                for future in as_completed(futures):
                    try:
                        created = future.result()
                        created_users += created
                    except Exception as e:
                        print(f"Error en lote: {str(e)}")
            
            elapsed = time.time() - start
            print(f"\n✓ {created_users} usuarios creados en {elapsed:.2f}s ({created_users/elapsed:.0f} usuarios/seg)")
        
        # Crear transacciones
        print(f"\n💰 Creando transacciones de prueba...")
        start = time.time()
        
        tx_batches = 20
        created_txs = 0
        
        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = [
                executor.submit(create_test_transactions_batch, i, 100)
                for i in range(tx_batches)
            ]
            
            for future in as_completed(futures):
                try:
                    created = future.result()
                    created_txs += created
                except Exception as e:
                    print(f"Error: {str(e)}")
        
        elapsed = time.time() - start
        print(f"✓ {created_txs} transacciones creadas en {elapsed:.2f}s")
        
        # Crear tickets de recarga
        create_test_recharge_tickets(1000)
        
        # Ejecutar pruebas de rendimiento
        run_performance_tests()
        
        # Mostrar estadísticas finales
        print("\n📈 ESTADÍSTICAS FINALES:")
        total_users = User.query.count()
        total_business = User.query.filter_by(role="business").count()
        total_txs = Transaction.query.count()
        total_tickets = RechargeTicket.query.count()
        
        from sqlalchemy import func
        total_volume = db.session.query(func.coalesce(func.sum(Transaction.amount), 0)).scalar()
        
        print(f"  • Usuarios totales: {total_users:,}")
        print(f"  • Comercios: {total_business:,}")
        print(f"  • Transacciones: {total_txs:,}")
        print(f"  • Tickets recarga: {total_tickets:,}")
        print(f"  • Volumen transacciones: ${total_volume:,.2f}")
        
        print("\n✅ Datos de prueba generados exitosamente")
        print("\n💡 Para iniciar con Gunicorn:")
        print("   gunicorn -c gunicorn_config.py app:create_app()")
        print("\n💡 Para desarrollo local:")
        print("   python app.py")
        print("="*60)


if __name__ == "__main__":
    main()
