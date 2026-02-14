"""
WapMoney Session Model - Gestor robusto de sesiones multi-dispositivo

ARQUITECTURA:
- Cada login crea UN nuevo registro en tabla Session
- Tabla Session es la "fuente de verdad", no la cookie
- Cookie solo contiene token_id que apunta a registro en tabla
- Validación sucede en tabla (BD), no en cookie firmada
- Permite múltiples sesiones PERO aisladas por ID único
"""

from datetime import datetime, timedelta
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Index, Text
from . import db
import secrets
import json


class Session(db.Model):
    """
    Tabla de sesiones - FUENTE DE VERDAD para autenticación
    
    No confiar NUNCA en cookie, SIEMPRE validar contra esta tabla.
    """
    __tablename__ = "session"
    
    id = Column(Integer, primary_key=True)
    
    # usuario_id: Un usuario puede tener múltiples sesiones (multi-devices)
    # PERO cada sesión es aislada e independiente
    user_id = Column(Integer, nullable=False, index=True)
    
    # Token único del navegador/dispositivo
    # Generado criptográficamente, imposible de falsificar
    token = Column(String(128), unique=True, nullable=False, index=True)
    
    # Device fingerprint: dispositivo + navegador
    device_fingerprint = Column(String(255), nullable=True)
    user_agent = Column(String(512), nullable=True)
    ip_address = Column(String(45), nullable=True)
    
    # Metadatos adicionales (serializado)
    session_data = Column(Text, default="{}")
    
    # Time controls
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_activity = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    expires_at = Column(DateTime, nullable=False, index=True)
    
    # Status flags
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    is_revoked = Column(Boolean, default=False, nullable=False, index=True)
    revoke_reason = Column(String(255))
    
    # CRITICAL: Cuando otro dispositivo del mismo usuario inicia sesión
    # este flag indica si debería ser revocado (single_session_per_user=True)
    is_conflicting = Column(Boolean, default=False, nullable=False)
    
    # Índices para queries rápidas
    __table_args__ = (
        Index('idx_user_active', 'user_id', 'is_active'),
        Index('idx_token_active', 'token', 'is_active', 'is_revoked'),
        Index('idx_expires', 'expires_at'),
        Index('idx_conflict', 'is_conflicting'),
    )
    
    def __repr__(self):
        return f"<Session {self.id} user={self.user_id} active={self.is_active}>"
    
    @staticmethod
    def generate_token():
        """Generar token criptográfico seguro (imposible de falsificar)."""
        return secrets.token_urlsafe(96)
    
    def is_valid(self):
        """
        Validar que esta sesión sea válida.
        
        Retorna False si:
        - Está revocada
        - Está en conflicto (otro dispositivo inició sesión)
        - Expiró
        - No está activa
        """
        if self.is_revoked:
            return False
        if self.is_conflicting:
            return False
        if datetime.utcnow() >= self.expires_at:
            return False
        if not self.is_active:
            return False
        return True
    
    def mark_conflicting(self, reason="Otro dispositivo inició sesión"):
        """Marcar esta sesión como conflictiva (otro dispositivo)."""
        self.is_conflicting = True
        self.revoke_reason = reason
        db.session.commit()
    
    def revoke(self, reason="Revocada por usuario"):
        """Revocar esta sesión."""
        self.is_revoked = True
        self.is_active = False
        self.revoke_reason = reason
        db.session.commit()
    
    def update_activity(self):
        """Actualizar tiempo de última actividad."""
        self.last_activity = datetime.utcnow()
        db.session.commit()
    
    @staticmethod
    def create_for_user(user_id, user_agent="", ip_address="", 
                       ttl_days=30, handle_conflicts=True):
        """
        Crear nueva sesión para un usuario.
        
        Args:
            user_id: ID del usuario
            user_agent: User-Agent del navegador
            ip_address: IP del cliente
            ttl_days: Tiempo de vida (días)
            handle_conflicts: Si True, revoca otras sesiones del usuario
        
        Retorna:
            Session object (sin guardar)
        """
        # Crear nueva sesión
        session_obj = Session(
            user_id=user_id,
            token=Session.generate_token(),
            user_agent=user_agent,
            ip_address=ip_address,
            device_fingerprint=f"{user_agent}:{ip_address}",
            expires_at=datetime.utcnow() + timedelta(days=ttl_days),
        )
        
        db.session.add(session_obj)
        db.session.flush()  # Obtener el ID antes de commit
        
        # Si se permite solo 1 sesión por usuario, revocar las antiguas
        if handle_conflicts:
            old_sessions = Session.query.filter(
                Session.user_id == user_id,
                Session.id != session_obj.id,
                Session.is_active == True,
                Session.is_revoked == False
            ).all()
            
            for old in old_sessions:
                old.mark_conflicting("Login desde otro dispositivo")
        
        db.session.commit()
        return session_obj
    
    @staticmethod
    def get_valid_session(token):
        """
        Obtener sesión válida por token.
        
        Retorna None si la sesión:
        - No existe
        - Está revocada
        - Está en conflicto
        - Expiró
        - No está activa
        """
        session_obj = Session.query.filter_by(token=token).first()
        
        if not session_obj:
            return None
        
        if not session_obj.is_valid():
            return None
        
        return session_obj
    
    @staticmethod
    def get_user_sessions(user_id, include_invalid=False):
        """Obtener todas las sesiones de un usuario."""
        query = Session.query.filter_by(user_id=user_id)
        
        if not include_invalid:
            query = query.filter_by(is_revoked=False, is_conflicting=False)
            query = query.filter(Session.expires_at > datetime.utcnow())
            query = query.filter_by(is_active=True)
        
        return query.order_by(Session.last_activity.desc()).all()
    
    @staticmethod
    def revoke_all_user_sessions(user_id, reason="Logout de todos los dispositivos"):
        """Revocar TODAS las sesiones de un usuario (logout global)."""
        sessions = Session.query.filter_by(user_id=user_id).all()
        for s in sessions:
            s.revoke(reason)
    
    @staticmethod
    def cleanup_expired():
        """Borrar sesiones expiradas (ejecutar periódicamente)."""
        expired = Session.query.filter(
            Session.expires_at <= datetime.utcnow()
        ).delete()
        db.session.commit()
        return expired
