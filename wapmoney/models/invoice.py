from sqlalchemy import Column, Integer, Numeric, String, DateTime, Boolean, ForeignKey, Index
from datetime import datetime, timedelta

try:
    from . import db
except ImportError:
    from models import db


def default_expires_at():
    """Función helper para calcular expires_at."""
    return datetime.utcnow() + timedelta(minutes=10)


class Invoice(db.Model):
    """Factura digital temporal para pagos usuario -> comercio."""

    __tablename__ = "invoice"

    id = Column(Integer, primary_key=True)
    code = Column(String(50), unique=True, nullable=False, index=True)
    business_id = Column(Integer, ForeignKey("user.id"), nullable=False, index=True)
    buyer_id = Column(Integer, ForeignKey("user.id"), nullable=True, index=True)
    amount = Column(Numeric(12, 2), nullable=False)
    description = Column(String(255), nullable=True)
    kind = Column(String(20), nullable=False, index=True)
    is_paid = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    expires_at = Column(DateTime, default=default_expires_at, nullable=False)
    paid_at = Column(DateTime, nullable=True)
    
    __table_args__ = (
        Index('idx_business_paid', 'business_id', 'is_paid'),
        Index('idx_buyer_paid', 'buyer_id', 'is_paid'),
        Index('idx_expires_paid', 'expires_at', 'is_paid'),
    )

