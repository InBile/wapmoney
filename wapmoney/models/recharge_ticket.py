from sqlalchemy import Column, Integer, String, Numeric, Boolean, DateTime, Index
from datetime import datetime
try:
    from . import db
except ImportError:
    from models import db

class RechargeTicket(db.Model):
    __tablename__ = "recharge_ticket"
    
    id = Column(Integer, primary_key=True)
    code = Column(String(50), unique=True, nullable=False, index=True)
    amount = Column(Numeric(12, 2), nullable=False)
    is_used = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    used_at = Column(DateTime, nullable=True)
    used_by_user_id = Column(Integer, nullable=True)
    
    __table_args__ = (
        Index('idx_code_used', 'code', 'is_used'),
        Index('idx_is_used', 'is_used'),
    )
