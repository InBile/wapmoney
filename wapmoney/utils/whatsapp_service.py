"""
Servicio de WhatsApp Business para notificaciones de transacciones.
Soporta múltiples proveedores: Green-API, Twilio, Webhook personalizado.
"""

import requests
import logging
from typing import Optional, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)


class WhatsAppService:
    """Servicio centralizado para enviar notificaciones por WhatsApp."""
    
    def __init__(self, app=None):
        self.app = app
        self.config = {}
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """Inicializar el servicio con configuración de la app."""
        self.app = app
        self.config = {
            'enabled': app.config.get('WHATSAPP_ENABLED', False),
            'api_type': app.config.get('WHATSAPP_API_TYPE', 'green-api'),
            'business_number': app.config.get('WHATSAPP_BUSINESS_NUMBER', '+240555218661'),
            'green_api': {
                'instance_id': app.config.get('GREEN_API_INSTANCE_ID', ''),
                'access_token': app.config.get('GREEN_API_ACCESS_TOKEN', ''),
            },
            'twilio': {
                'account_sid': app.config.get('TWILIO_ACCOUNT_SID', ''),
                'auth_token': app.config.get('TWILIO_AUTH_TOKEN', ''),
                'whatsapp_number': app.config.get('TWILIO_WHATSAPP_NUMBER', ''),
            },
            'webhook': {
                'url': app.config.get('WHATSAPP_WEBHOOK_URL', ''),
                'key': app.config.get('WHATSAPP_WEBHOOK_KEY', ''),
            }
        }
    
    def send_transaction_notification(
        self,
        recipient_phone: str,
        sender_name: str,
        amount: float,
        currency: str = 'XAF',
        transaction_id: Optional[str] = None,
        is_received: bool = True
    ) -> Dict[str, Any]:
        """
        Enviar notificación de transacción por WhatsApp.
        
        Args:
            recipient_phone: Número de teléfono del destinatario (ej: +240555218661)
            sender_name: Nombre del remitente
            amount: Monto de la transacción
            currency: Moneda (default: XAF)
            transaction_id: ID de la transacción (opcional)
            is_received: True si es transacción recibida, False si es enviada
        
        Returns:
            Dict con status y detalles del envío
        """
        
        if not self.config['enabled']:
            logger.info("WhatsApp notifications disabled")
            return {
                'success': False,
                'message': 'WhatsApp notifications disabled',
                'status': 'disabled'
            }
        
        # Validar y formatear número
        phone = self._format_phone(recipient_phone)
        if not phone:
            logger.warning(f"Invalid phone number: {recipient_phone}")
            return {
                'success': False,
                'message': 'Invalid phone number',
                'status': 'invalid_phone'
            }
        
        # Construir mensaje
        message = self._build_message(
            sender_name=sender_name,
            amount=amount,
            currency=currency,
            transaction_id=transaction_id,
            is_received=is_received
        )
        
        # Enviar según el proveedor configurado
        api_type = self.config['api_type']
        
        try:
            if api_type == 'green-api':
                return self._send_green_api(phone, message)
            elif api_type == 'twilio':
                return self._send_twilio(phone, message)
            elif api_type == 'webhook':
                return self._send_webhook(phone, message)
            else:
                logger.error(f"Unknown WhatsApp API type: {api_type}")
                return {
                    'success': False,
                    'message': f'Unknown API type: {api_type}',
                    'status': 'unknown_type'
                }
        
        except Exception as e:
            logger.error(f"Error sending WhatsApp notification: {str(e)}", exc_info=True)
            return {
                'success': False,
                'message': str(e),
                'status': 'error'
            }
    
    def _format_phone(self, phone: str) -> Optional[str]:
        """Formatear y validar número de teléfono."""
        if not phone:
            return None
        
        # Remover espacios y caracteres especiales
        phone = phone.strip().replace(' ', '').replace('-', '')
        
        # Si comienza con +, está bien
        if phone.startswith('+'):
            return phone
        
        # Si no, intentar un formato estándar
        if phone.startswith('240'):
            return '+' + phone
        
        # Si es local sin país, asumir +240
        if len(phone) == 9 or len(phone) == 10:
            return '+240' + phone.lstrip('0')
        
        return None
    
    def _build_message(
        self,
        sender_name: str,
        amount: float,
        currency: str,
        transaction_id: Optional[str],
        is_received: bool
    ) -> str:
        """Construir mensaje de notificación."""
        
        timestamp = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        
        if is_received:
            message = f"""💰 *Dinero recibido*

Has recibido *{amount:,.2f} {currency}* de *{sender_name}*

📅 {timestamp}"""
        else:
            message = f"""✅ *Transferencia enviada*

Enviaste *{amount:,.2f} {currency}* a *{sender_name}*

📅 {timestamp}"""
        
        if transaction_id:
            message += f"\n📝 ID: {transaction_id}"
        
        message += "\n\n🔐 WapMoney - Tu billetera segura"
        
        return message
    
    def _send_green_api(self, phone: str, message: str) -> Dict[str, Any]:
        """Enviar a través de Green-API."""
        
        instance_id = self.config['green_api']['instance_id']
        access_token = self.config['green_api']['access_token']
        
        if not instance_id or not access_token:
            logger.warning("Green-API credentials not configured")
            return {
                'success': False,
                'message': 'Green-API credentials not configured',
                'status': 'not_configured'
            }
        
        url = f"https://api.green-api.com/waMessage/SendMessage/{instance_id}/{access_token}"
        
        # Formatear número sin el +
        chat_id = phone.lstrip('+') + "@c.us"
        
        payload = {
            "chatId": chat_id,
            "message": message
        }
        
        try:
            response = requests.post(url, json=payload, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('idMessage'):
                    logger.info(f"WhatsApp message sent via Green-API to {phone}")
                    return {
                        'success': True,
                        'message': 'Message sent successfully',
                        'status': 'sent',
                        'message_id': data.get('idMessage')
                    }
            
            logger.error(f"Green-API error: {response.status_code} - {response.text}")
            return {
                'success': False,
                'message': f'Green-API error: {response.status_code}',
                'status': 'api_error'
            }
        
        except requests.Timeout:
            logger.error("Green-API request timeout")
            return {
                'success': False,
                'message': 'Request timeout',
                'status': 'timeout'
            }
    
    def _send_twilio(self, phone: str, message: str) -> Dict[str, Any]:
        """Enviar a través de Twilio."""
        
        account_sid = self.config['twilio']['account_sid']
        auth_token = self.config['twilio']['auth_token']
        whatsapp_number = self.config['twilio']['whatsapp_number']
        
        if not all([account_sid, auth_token, whatsapp_number]):
            logger.warning("Twilio credentials not configured")
            return {
                'success': False,
                'message': 'Twilio credentials not configured',
                'status': 'not_configured'
            }
        
        url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages.json"
        
        payload = {
            'From': f'whatsapp:{whatsapp_number}',
            'To': f'whatsapp:{phone}',
            'Body': message
        }
        
        try:
            response = requests.post(
                url,
                data=payload,
                auth=(account_sid, auth_token),
                timeout=10
            )
            
            if response.status_code == 201:
                data = response.json()
                logger.info(f"WhatsApp message sent via Twilio to {phone}")
                return {
                    'success': True,
                    'message': 'Message sent successfully',
                    'status': 'sent',
                    'message_id': data.get('sid')
                }
            
            logger.error(f"Twilio error: {response.status_code} - {response.text}")
            return {
                'success': False,
                'message': f'Twilio error: {response.status_code}',
                'status': 'api_error'
            }
        
        except requests.Timeout:
            logger.error("Twilio request timeout")
            return {
                'success': False,
                'message': 'Request timeout',
                'status': 'timeout'
            }
    
    def _send_webhook(self, phone: str, message: str) -> Dict[str, Any]:
        """Enviar a través de webhook personalizado."""
        
        webhook_url = self.config['webhook']['url']
        webhook_key = self.config['webhook']['key']
        
        if not webhook_url:
            logger.warning("Webhook URL not configured")
            return {
                'success': False,
                'message': 'Webhook URL not configured',
                'status': 'not_configured'
            }
        
        headers = {
            'Content-Type': 'application/json'
        }
        
        if webhook_key:
            headers['X-Webhook-Key'] = webhook_key
        
        payload = {
            'phone': phone,
            'message': message,
            'timestamp': datetime.now().isoformat()
        }
        
        try:
            response = requests.post(webhook_url, json=payload, headers=headers, timeout=10)
            
            if response.status_code in [200, 201]:
                logger.info(f"WhatsApp message sent via webhook to {phone}")
                return {
                    'success': True,
                    'message': 'Message sent successfully',
                    'status': 'sent'
                }
            
            logger.error(f"Webhook error: {response.status_code} - {response.text}")
            return {
                'success': False,
                'message': f'Webhook error: {response.status_code}',
                'status': 'api_error'
            }
        
        except requests.Timeout:
            logger.error("Webhook request timeout")
            return {
                'success': False,
                'message': 'Request timeout',
                'status': 'timeout'
            }


# Crear instancia global
whatsapp_service = WhatsAppService()
