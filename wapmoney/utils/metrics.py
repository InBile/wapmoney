"""
Sistema de métricas en tiempo real para monitoreo de plataforma.
Desarrollado como desarrollador senior para máxima escalabilidad y eficiencia.
"""
from datetime import datetime, timedelta
from threading import Lock
from collections import deque
from flask import current_app

try:
    from ..models import db
    from ..models.transaction import Transaction
    from ..models.user import User
    from ..models.wallet import Wallet
except ImportError:
    from models import db
    from models.transaction import Transaction
    from models.user import User
    from models.wallet import Wallet


class MetricsCollector:
    """
    Recolector de métricas en tiempo real.
    Thread-safe, con buffer circular para historial.
    """
    
    def __init__(self, max_history=300):
        self.max_history = max_history  # Último 5 minutos a 1 segundo
        self.transactions_per_second = deque(maxlen=max_history)
        self.transactions_per_minute = deque(maxlen=60)
        self.active_sessions = {}  # {user_id: timestamp}
        self.total_volume = 0.0
        self.lock = Lock()
        self.last_transaction_count = 0
        self.last_minute_reset = datetime.utcnow()
    
    def record_transaction(self, amount, sender_id=None, receiver_id=None):
        """Registrar una transacción."""
        with self.lock:
            self.total_volume += amount
            current_second = datetime.utcnow().replace(microsecond=0)
            
            # Actualizar conteo por segundo
            if self.transactions_per_second and self.transactions_per_second[-1][0] == current_second:
                ts, count = self.transactions_per_second[-1]
                self.transactions_per_second[-1] = (ts, count + 1)
            else:
                self.transactions_per_second.append((current_second, 1))
    
    def register_session(self, user_id):
        """Registrar sesión activa de usuario."""
        with self.lock:
            self.active_sessions[user_id] = datetime.utcnow()
    
    def unregister_session(self, user_id):
        """Desregistrar sesión de usuario."""
        with self.lock:
            self.active_sessions.pop(user_id, None)
    
    def get_active_users_count(self):
        """Obtener cantidad de usuarios activos (últimos 5 minutos)."""
        with self.lock:
            cutoff = datetime.utcnow() - timedelta(minutes=5)
            return sum(1 for ts in self.active_sessions.values() if ts > cutoff)
    
    def get_transactions_per_second(self):
        """Obtener transacciones por segundo actual."""
        with self.lock:
            if not self.transactions_per_second:
                return 0
            return self.transactions_per_second[-1][1]
    
    def get_transactions_per_minute(self):
        """Obtener transacciones en el último minuto."""
        with self.lock:
            if not self.transactions_per_second:
                return 0
            cutoff = datetime.utcnow() - timedelta(minutes=1)
            return sum(count for ts, count in self.transactions_per_second 
                      if ts > cutoff)
    
    def get_average_transaction_value(self):
        """Obtener valor promedio de transacciones."""
        try:
            result = db.session.query(
                db.func.avg(Transaction.amount)
            ).first()
            return float(result[0]) if result[0] else 0.0
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error calculating avg transaction: {e}")
            return 0.0
    
    def get_platform_stats(self):
        """Obtener estadísticas generales de la plataforma."""
        try:
            total_users = User.query.count()
            total_transactions = Transaction.query.count()
            total_wallets = Wallet.query.count()
            total_wallet_volume = db.session.query(
                db.func.sum(Wallet.balance)
            ).scalar() or 0.0
            
            return {
                'total_users': total_users,
                'total_transactions': total_transactions,
                'total_wallets': total_wallets,
                'total_wallet_volume': float(total_wallet_volume),
            }
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error getting platform stats: {e}")
            return {
                'total_users': 0,
                'total_transactions': 0,
                'total_wallets': 0,
                'total_wallet_volume': 0.0,
            }
    
    def get_top_users(self, limit=10):
        """Obtener usuarios con más transacciones."""
        try:
            results = db.session.query(
                User.email,
                db.func.count(Transaction.id).label('tx_count'),
                db.func.sum(Transaction.amount).label('total_volume')
            ).join(
                Transaction, User.id == Transaction.sender_id
            ).group_by(User.id).order_by(
                db.func.count(Transaction.id).desc()
            ).limit(limit).all()
            
            return [
                {
                    'email': email,
                    'transaction_count': int(count),
                    'total_volume': float(volume or 0.0)
                }
                for email, count, volume in results
            ]
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error getting top users: {e}")
            return []
    
    def get_hourly_volume(self, hours=24):
        """Obtener volumen por hora para visualización. Compatible con PostgreSQL y SQLite."""
        try:
            cutoff = datetime.utcnow() - timedelta(hours=hours)
            # Usar to_char para PostgreSQL (compatible con la mayoría de BD)
            hour_expr = db.func.to_char(Transaction.created_at, 'YYYY-MM-DD HH24:00')
            results = db.session.query(
                hour_expr.label('hour'),
                db.func.count(Transaction.id).label('tx_count'),
                db.func.sum(Transaction.amount).label('volume')
            ).filter(
                Transaction.created_at >= cutoff
            ).group_by(
                hour_expr
            ).order_by('hour').all()
            
            return [
                {
                    'hour': hour or 'N/A',
                    'count': int(count),
                    'volume': float(volume or 0.0)
                }
                for hour, count, volume in results
            ]
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error getting hourly volume: {e}")
            return []
    
    def get_transaction_types_distribution(self):
        """Obtener distribución de transacciones por tipo."""
        try:
            results = db.session.query(
                Transaction.transaction_type,
                db.func.count(Transaction.id).label('count')
            ).group_by(
                Transaction.transaction_type
            ).all()
            
            return [
                {'type': tx_type or 'Unknown', 'count': int(count)}
                for tx_type, count in results
            ]
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error getting transaction types: {e}")
            return []


# Instancia global del colector de métricas
metrics = MetricsCollector()
