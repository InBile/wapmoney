from sqlalchemy import Column, Integer, Numeric, String, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from datetime import datetime
try:
    from . import db
except ImportError:
    from models import db

class Transaction(db.Model):
    __tablename__ = "transaction"
    
    id = Column(Integer, primary_key=True)
    sender_id = Column(Integer, ForeignKey("user.id"), nullable=True, index=True)
    receiver_id = Column(Integer, ForeignKey("user.id"), nullable=True, index=True)
    amount = Column(Numeric(12, 2), nullable=False)
    currency = Column(String(5), default='XAF', nullable=False)
    type = Column(String(50), nullable=False, index=True)
    transaction_type = Column(String(50), nullable=True, index=True)  # Alias para compatibilidad
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    status = Column(String(20), default='completed', nullable=False, index=True)
    
    # Relaciones para optimizar queries
    sender = relationship("User", foreign_keys=[sender_id], backref="sent_transactions")
    receiver = relationship("User", foreign_keys=[receiver_id], backref="received_transactions")
    
    # Índices compuestos para queries frecuentes
    __table_args__ = (
        Index('idx_sender_receiver_timestamp', 'sender_id', 'receiver_id', 'timestamp'),
        Index('idx_sender_timestamp', 'sender_id', 'timestamp'),
        Index('idx_receiver_timestamp', 'receiver_id', 'timestamp'),
        Index('idx_type_timestamp', 'type', 'timestamp'),
    )
    
    def __repr__(self):
        return f"<Transaction {self.id} {self.type}>"
