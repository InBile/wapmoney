from sqlalchemy import Column, Integer, Numeric, ForeignKey, Index
try:
    from . import db
except ImportError:
    from models import db

class Wallet(db.Model):
    __tablename__ = "wallet"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('user.id'), unique=True, nullable=False, index=True)
    balance = Column(Numeric(12, 2), default=0, nullable=False)
    
    __table_args__ = (
        Index('idx_user_id_balance', 'user_id', 'balance'),
    )
    
    def __repr__(self):
        return f"<Wallet user_id={self.user_id} balance={self.balance}>"
