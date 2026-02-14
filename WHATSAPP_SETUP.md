# Guía: Configuración de WhatsApp Business en WapMoney

## 📱 Descripción
WapMoney envía notificaciones automáticas de transacciones por WhatsApp Business al número de teléfono del usuario que recibe dinero.

**Número de WhatsApp Business predeterminado:** `+240555218661`

## 🔧 Opciones de Integración

WapMoney soporta 3 proveedores diferentes de WhatsApp:

## Opción 1: Green-API (Recomendado - Gratis con plan básico)

### Ventajas:
- ✅ Gratis para primeros 50 mensajes/mes
- ✅ Fácil de configurar
- ✅ No requiere servidor Node.js
- ✅ API simple y confiable

### Pasos:

1. **Registrarse en Green-API:**
   - Ir a https://green-api.com/
   - Crear cuenta gratuita
   - Descargar WhatsApp desde el link proporcionado

2. **Obtener credenciales:**
   - En el dashboard: copiar `Instance ID`
   - En el dashboard: copiar `API Token`

3. **Configurar en Render (o servidor):**
   ```bash
   # Agregar variables de entorno en Render
   WHATSAPP_ENABLED=true
   WHATSAPP_API_TYPE=green-api
   GREEN_API_INSTANCE_ID=your_instance_id_here
   GREEN_API_ACCESS_TOKEN=your_token_here
   ```

4. **Verificar números permitidos:**
   - Green-API requiere que los números a donde envíes estén registrados
   - Al recibir mensaje de un número, automáticamente se activa

---

## Opción 2: Twilio (Oficial pero de Pago)

### Ventajas:
- ✅ Oficial de WhatsApp
- ✅ Muy confiable y profesional
- ⚠️ Requiere pago (aproximadamente $0.01 USD por mensaje)

### Pasos:

1. **Registrarse en Twilio:**
   - Ir a https://www.twilio.com/
   - Crear cuenta
   - Ir a Console → WhatsApp Sandbox

2. **Obtener credenciales:**
   - `Account SID`: visible en el dashboard
   - `Auth Token`: visible en el dashboard
   - `WhatsApp Number`: como `whatsapp:+14155238886` (número sandbox)

3. **Producción (requiere aprobación):**
   - Solicitar acceso a WhatsApp Business API
   - Pasar validación de Twilio
   - Usar tu número de WhatsApp Business

4. **Configurar en Render:**
   ```bash
   WHATSAPP_ENABLED=true
   WHATSAPP_API_TYPE=twilio
   TWILIO_ACCOUNT_SID=your_sid_here
   TWILIO_AUTH_TOKEN=your_token_here
   TWILIO_WHATSAPP_NUMBER=+your_whatsapp_number
   ```

---

## Opción 3: Webhook Personalizado

### Ventajas:
- ✅ Máxima flexibilidad
- ✅ Puedes usar cualquier proveedor
- ⚠️ Requiere configuración adicional

### Pasos:

1. **Implementar tu webhook:**
   Ejemplo con Node.js + Baileys (WhatsApp Web):
   ```javascript
   const express = require('express');
   const app = express();
   app.post('/whatsapp/send', async (req, res) => {
       const { phone, message } = req.body;
       // Implementar lógica de envío con Baileys u otro
       res.json({ success: true });
   });
   ```

2. **Configurar en Render:**
   ```bash
   WHATSAPP_ENABLED=true
   WHATSAPP_API_TYPE=webhook
   WHATSAPP_WEBHOOK_URL=https://your-webhook-server.com/whatsapp/send
   WHATSAPP_WEBHOOK_KEY=your_secret_key_here
   ```

---

## 🔐 Configuración de Variables de Entorno

En **Render Dashboard**:
1. Ir al proyecto WapMoney
2. Settings → Environment
3. Agregar las variables según la opción elegida:

### Green-API:
```
WHATSAPP_ENABLED=true
WHATSAPP_API_TYPE=green-api
WHATSAPP_BUSINESS_NUMBER=+240555218661
GREEN_API_INSTANCE_ID=1101829216
GREEN_API_ACCESS_TOKEN=d0a2f4c8b1e9f7d3a5c2b8e1f4d7a9c2
```

### Twilio:
```
WHATSAPP_ENABLED=true
WHATSAPP_API_TYPE=twilio
WHATSAPP_BUSINESS_NUMBER=+240555218661
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=your_auth_token_here
TWILIO_WHATSAPP_NUMBER=+14155238886
```

### Webhook:
```
WHATSAPP_ENABLED=true
WHATSAPP_API_TYPE=webhook
WHATSAPP_BUSINESS_NUMBER=+240555218661
WHATSAPP_WEBHOOK_URL=https://api.ejemplo.com/whatsapp/send
WHATSAPP_WEBHOOK_KEY=your_secret_key_12345
```

---

## 📊 Formato del Mensaje

Cuando un usuario recibe una transferencia, el mensaje incluye:

```
💰 *Dinero recibido*

Has recibido *1,250.50 XAF* de *Juan Pérez*

📅 13/02/2026 14:30:45
📝 ID: 12345

🔐 WapMoney - Tu billetera segura
```

---

## 🧪 Prueba Local

Si quieres probar antes de desplegar:

```python
from wapmoney.utils.whatsapp_service import whatsapp_service

# Inicializar con app
whatsapp_service.init_app(app)

# Enviar prueba
result = whatsapp_service.send_transaction_notification(
    recipient_phone="+240555218661",
    sender_name="Test User",
    amount=1000.00,
    currency="XAF",
    is_received=True
)

print(result)
# {
#     'success': True|False,
#     'message': 'Message sent successfully' | 'Error message',
#     'status': 'sent' | 'error' | 'not_configured' | etc,
#     'message_id': 'id_if_available'
# }
```

---

## 📞 Números Soportados

El servicio soporta múltiples formatos de teléfono:
- `+240555218661` ✓
- `240555218661` ✓
- `0555218661` ✓
- `555218661` ✓ (asume +240)

---

## ⚠️ Solución de Problemas

### "WhatsApp notifications disabled"
- Verificar que `WHATSAPP_ENABLED=true` está configurado
- Hacer restart del servidor

### "Green-API credentials not configured"
- Verificar que `GREEN_API_INSTANCE_ID` y `GREEN_API_ACCESS_TOKEN` están presentes
- Copiar correctamente sin espacios en blanco

### Números no reciben mensajes
- **Green-API:** El número debe haber recibido al menos 1 mensaje de la instancia
- **Twilio:** En sandbox, solo funcionan números verificados en Twilio Console
- **Webhook:** Verificar que el endpoint está accesible y retorna status 200

### Timeout al enviar
- Incrementar timeout en los ajustes
- Verificar conexión a internet del servidor

---

## 🚀 Próximos Pasos

Para producción con 500K usuarios:

1. **Green-API:**
   - Pasar de plan Sandbox a plan Pro
   - Aproximadamente $5-10 USD/mes

2. **Twilio:**
   - Verifying senders para acceso ilimitado
   - Dedicarse a un número empresarial

3. **Monitoreo:**
   - Configurar alertas de fallos de mensajes
   - Registrar métricas de envíos exitosos

---

## 📝 Código Actualizado

El código ya está integrado en:
- `wapmoney/utils/whatsapp_service.py` - Servicio principal
- `wapmoney/app.py` - Integración en ruta `/send`
- `wapmoney/config.py` - Configuración centralizada

Cuando un usuario realiza una transferencia, automáticamente se intenta enviar el WhatsApp al receptor.

---

**Última actualización:** 13/02/2026  
**Versión:** 1.0 (Beta)
