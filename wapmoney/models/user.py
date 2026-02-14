from sqlalchemy import Column, Integer, String, Boolean, Index, DateTime
from datetime import datetime
try:
    from . import db
except ImportError:
    from models import db

class User(db.Model):
    __tablename__ = "user"
    
    id = Column(Integer, primary_key=True)
    phone = Column(String(20), unique=True, nullable=False, index=True)
    email = Column(String(120), unique=True, nullable=False, index=True)
    full_name = Column(String(120), nullable=True, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, index=True)
    is_active = Column(Boolean, default=True, index=True)
    merchant_type = Column(String(50), nullable=True)
    wap_code = Column(String(30), unique=True, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Índices compuestos para queries frecuentes
    __table_args__ = (
        Index('idx_email_role', 'email', 'role'),
        Index('idx_phone_role', 'phone', 'role'),
        Index('idx_role_active', 'role', 'is_active'),
    )
    
    def __repr__(self):
        return f"<User {self.id} {self.phone}>"
