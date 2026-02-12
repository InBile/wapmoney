/**
 * WapMoney WebSocket Client
 * Conexión en tiempo real para notificaciones
 */

class WapMoneyWebSocket {
  constructor() {
    this.socket = null;
    this.isConnected = false;
    this.userId = document.body.dataset.userId;
    this.reconnectAttempts = 0;
    this.maxReconnectAttempts = 5;
    this.reconnectDelay = 3000;
    
    if (this.userId) {
      this.connect();
    }
  }

  connect() {
    try {
      // Conectar con Socket.IO
      this.socket = io({
        transports: ['websocket', 'polling'],
        reconnection: true,
        reconnectionDelay: this.reconnectDelay,
        reconnectionDelayMax: 5000,
        reconnectionAttempts: this.maxReconnectAttempts
      });

      this.setupEventListeners();
    } catch (error) {
      console.error('Error al conectar WebSocket:', error);
    }
  }

  setupEventListeners() {
    // Conexión establecida
    this.socket.on('connect', () => {
      this.isConnected = true;
      this.reconnectAttempts = 0;
      console.log('✓ WebSocket conectado');
      
      // Suscribirse a notificaciones
      this.subscribe();
      
      // Mostrar indicador de conexión
      this.updateConnectionStatus(true);
    });

    // Desconexión
    this.socket.on('disconnect', () => {
      this.isConnected = false;
      console.log('✗ WebSocket desconectado');
      this.updateConnectionStatus(false);
    });

    // Respuesta de conexión
    this.socket.on('connection_response', (data) => {
      console.log('Conexión confirmada:', data);
    });

    // Transacción recibida
    this.socket.on('transaction_received', (data) => {
      this.handleTransactionReceived(data);
    });

    // Transacción enviada
    this.socket.on('transaction_sent', (data) => {
      this.handleTransactionSent(data);
    });

    // Error de conexión
    this.socket.on('connect_error', (error) => {
      console.error('Error de conexión:', error);
      this.reconnectAttempts++;
    });

    // Suscripción confirmada
    this.socket.on('subscribed', (data) => {
      console.log('Suscripción confirmada:', data);
    });
  }

  subscribe() {
    // Suscribirse a notificaciones de transacciones
    if (this.socket && this.isConnected) {
      this.socket.emit('notification_subscribe', {
        user_id: this.userId,
        timestamp: new Date().toISOString()
      });
    }
  }

  handleTransactionReceived(data) {
    // Manejar notificación de transacción recibida
    console.log('📥 Transacción recibida:', data);
    
    // Reproducir sonido de notificación
    this.playNotificationSound();
    
    // Mostrar notificación visual
    notificationSystem.showTransactionAlert(
      data.sender_name,
      data.amount,
      data.currency
    );
    
    // Actualizar billetera si hay endpoint disponible
    if (window.updateWalletBalance) {
      window.updateWalletBalance();
    }
  }

  handleTransactionSent(data) {
    // Manejar confirmación de transacción enviada
    console.log('📤 Transacción enviada:', data);
    
    // Mostrar animación de éxito
    notificationSystem.showTransactionSuccess(
      data.receiver_name,
      data.amount,
      data.currency
    );
  }

  updateConnectionStatus(isConnected) {
    // Actualizar indicador visual de conexión
    const indicator = document.getElementById('ws-connection-status');
    if (indicator) {
      if (isConnected) {
        indicator.className = 'ws-status ws-status-connected';
        indicator.title = 'Conectado a servidor en tiempo real';
      } else {
        indicator.className = 'ws-status ws-status-disconnected';
        indicator.title = 'Desconectado - reconectando...';
      }
    }
  }

  playNotificationSound() {
    // Reproducir sonido de notificación
    // Crear un sonido simple usando audio context
    try {
      const audioContext = new (window.AudioContext || window.webkitAudioContext)();
      const oscillator = audioContext.createOscillator();
      const gainNode = audioContext.createGain();
      
      oscillator.connect(gainNode);
      gainNode.connect(audioContext.destination);
      
      oscillator.frequency.value = 800;
      oscillator.type = 'sine';
      
      gainNode.gain.setValueAtTime(0.3, audioContext.currentTime);
      gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.5);
      
      oscillator.start(audioContext.currentTime);
      oscillator.stop(audioContext.currentTime + 0.5);
    } catch (error) {
      console.error('Error reproduciendo sonido:', error);
    }
  }

  send(event, data) {
    // Enviar mensaje a través de WebSocket
    if (this.socket && this.isConnected) {
      this.socket.emit(event, data);
    }
  }

  disconnect() {
    // Desconectar WebSocket
    if (this.socket) {
      this.socket.disconnect();
      this.isConnected = false;
    }
  }
}

// Instanciar cliente WebSocket cuando la página está lista
let wapMoneyWS = null;

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', () => {
    wapMoneyWS = new WapMoneyWebSocket();
  });
} else {
  wapMoneyWS = new WapMoneyWebSocket();
}
