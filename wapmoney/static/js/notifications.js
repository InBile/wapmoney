/**
 * WapMoney Notifications System
 * Maneja animaciones de confirmación y notificaciones en vivo
 */

// Ocultar pantalla de carga inicial cuando la página está lista
window.addEventListener('load', () => {
  const initialLoading = document.getElementById('wm-initial-loading');
  if (initialLoading) {
    initialLoading.classList.add('wm-loading-hidden');
    setTimeout(() => {
      initialLoading.remove();
    }, 300);
  }
});

class NotificationSystem {
  constructor() {
    this.notifications = [];
    this.initContainer();
    this.initWebSocket();
  }

  initContainer() {
    // Crear contenedor de notificaciones si no existe
    if (!document.getElementById('wm-notification-container')) {
      const container = document.createElement('div');
      container.id = 'wm-notification-container';
      container.className = 'wm-notification-container';
      document.body.appendChild(container);
    }
  }

  initWebSocket() {
    // Inicializar WebSocket para notificaciones en tiempo real
    // Se conec ta solo si el usuario está autenticado y no es admin
    const userId = document.body.dataset.userId;
    if (userId && !document.body.dataset.isAdmin) {
      this.setupLiveNotifications(userId);
    }
  }

  setupLiveNotifications(userId) {
    // Usar WebSocket si está disponible, de lo contrario usar polling
    if (window.wapMoneyWS) {
      console.log('Usando WebSocket para notificaciones en tiempo real');
      // El WebSocket ya se encarga de las notificaciones
      return;
    }
    
    // Fallback a polling si WebSocket no está disponible
    console.log('WebSocket no disponible, usando polling');
    setInterval(() => {
      this.checkForNotifications(userId);
    }, 5000); // Verificar cada 5 segundos
  }

  checkForNotifications(userId) {
    // Hacer fetch a un endpoint para obtener notificaciones pendientes
    fetch(`/api/notifications/${userId}`)
      .then(response => response.json())
      .then(data => {
        if (data.notifications && data.notifications.length > 0) {
          data.notifications.forEach(notification => {
            if (!this.notifications.some(n => n.id === notification.id)) {
              this.showNotification(notification);
              this.notifications.push(notification);
            }
          });
        }
      })
      .catch(error => console.error('Error checking notifications:', error));
  }

  /**
   * Mostrar animación de confirmación (V checkmark)
   */
  showSuccess(message = 'Éxito', duration = 3000) {
    const notification = {
      id: Date.now(),
      type: 'success',
      message: message,
      icon: '✓',
      duration: duration
    };
    this.showNotification(notification);
  }

  /**
   * Mostrar animación de error
   */
  showError(message = 'Error', duration = 4000) {
    const notification = {
      id: Date.now(),
      type: 'error',
      message: message,
      icon: '✕',
      duration: duration
    };
    this.showNotification(notification);
  }

  /**
   * Mostrar información
   */
  showInfo(message = 'Información', duration = 3000) {
    const notification = {
      id: Date.now(),
      type: 'info',
      message: message,
      icon: 'ℹ',
      duration: duration
    };
    this.showNotification(notification);
  }

  /**
   * Mostrar advertencia
   */
  showWarning(message = 'Advertencia', duration = 3500) {
    const notification = {
      id: Date.now(),
      type: 'warning',
      message: message,
      icon: '⚠',
      duration: duration
    };
    this.showNotification(notification);
  }

  /**
   * Mostrar transacción exitosa recibida
   */
  showTransactionAlert(senderName, amount, currency = 'XAF') {
    const notification = {
      id: Date.now() + Math.random(),
      type: 'transaction',
      message: `Ha recibido ${amount} ${currency} de ${senderName}`,
      icon: '💰',
      duration: 5000,
      isTransaction: true
    };
    this.showNotification(notification);
  }

  /**
   * Mostrar confirmación de transacción con animación de checkmark
   */
  showTransactionSuccess(receiverName, amount, currency = 'XAF') {
    const container = document.getElementById('wm-notification-container');
    
    // Crear elemento con animación de V
    const notification = document.createElement('div');
    notification.className = 'wm-notification wm-notification-transaction-success';
    notification.innerHTML = `
      <div class="wm-notification-checkmark">
        <div class="wm-checkmark-circle">
          <div class="wm-checkmark-mark"></div>
        </div>
      </div>
      <div class="wm-notification-content">
        <h3>¡Transacción exitosa!</h3>
        <p>Enviaste ${amount} ${currency} a ${receiverName}</p>
      </div>
    `;
    
    container.appendChild(notification);
    
    // Animar entrada
    setTimeout(() => {
      notification.classList.add('wm-notification-show');
    }, 10);
    
    // Mostrar durante 4 segundos
    setTimeout(() => {
      notification.classList.remove('wm-notification-show');
      setTimeout(() => {
        notification.remove();
      }, 300);
    }, 4000);
  }

  /**
   * Mostrar notificación genérica
   */
  showNotification(notification) {
    const container = document.getElementById('wm-notification-container');
    const element = document.createElement('div');
    element.className = `wm-notification wm-notification-${notification.type}`;
    
    const icon = notification.isTransaction ? notification.icon : this.getIcon(notification.type);
    
    element.innerHTML = `
      <span class="wm-notification-icon">${icon}</span>
      <span class="wm-notification-message">${notification.message}</span>
      <button class="wm-notification-close" onclick="this.parentElement.remove()">×</button>
    `;
    
    container.appendChild(element);
    
    // Animar entrada
    setTimeout(() => {
      element.classList.add('wm-notification-show');
    }, 10);
    
    // Remover automáticamente
    if (notification.duration > 0) {
      setTimeout(() => {
        element.classList.remove('wm-notification-show');
        setTimeout(() => {
          element.remove();
        }, 300);
      }, notification.duration);
    }
  }

  getIcon(type) {
    const icons = {
      success: '✓',
      error: '✕',
      info: 'ℹ',
      warning: '⚠',
      transaction: '💰'
    };
    return icons[type] || '•';
  }

  /**
   * Mostrar modal de confirmación
   */
  showConfirmModal(title, message, onConfirm, onCancel) {
    const modal = document.createElement('div');
    modal.className = 'wm-confirm-modal wm-modal';
    modal.innerHTML = `
      <div class="wm-modal-content">
        <div class="wm-modal-header">
          <h2>${title}</h2>
        </div>
        <div class="wm-modal-body">
          <p>${message}</p>
        </div>
        <div class="wm-modal-footer" style="display: flex; gap: 12px; padding: 20px; border-top: 1px solid var(--border-subtle);">
          <button class="wm-btn wm-btn-ghost" data-action="cancel">Cancelar</button>
          <button class="wm-btn wm-btn-primary" data-action="confirm">Confirmar</button>
        </div>
      </div>
    `;
    
    document.body.appendChild(modal);
    
    // Mostrar con animación
    setTimeout(() => {
      modal.classList.add('wm-modal-show');
    }, 10);
    
    // Manejar acciones
    modal.querySelector('[data-action="confirm"]').addEventListener('click', () => {
      this.closeConfirmModal(modal);
      if (onConfirm) onConfirm();
    });
    
    modal.querySelector('[data-action="cancel"]').addEventListener('click', () => {
      this.closeConfirmModal(modal);
      if (onCancel) onCancel();
    });
    
    // Cerrar al hacer clic fuera
    modal.addEventListener('click', (e) => {
      if (e.target === modal) {
        this.closeConfirmModal(modal);
        if (onCancel) onCancel();
      }
    });
  }

  closeConfirmModal(modal) {
    modal.classList.remove('wm-modal-show');
    setTimeout(() => {
      modal.remove();
    }, 300);
  }

  /**
   * Iniciar animación de carga
   */
  showLoadingScreen(message = 'Cargando...') {
    const loadingScreen = document.createElement('div');
    loadingScreen.id = 'wm-loading-screen';
    loadingScreen.className = 'wm-loading-screen';
    loadingScreen.innerHTML = `
      <div class="wm-loading-content">
        <div class="wm-loading-spinner"></div>
        <p>${message}</p>
      </div>
    `;
    
    document.body.appendChild(loadingScreen);
    return loadingScreen;
  }

  hideLoadingScreen() {
    const loadingScreen = document.getElementById('wm-loading-screen');
    if (loadingScreen) {
      loadingScreen.classList.add('wm-loading-hidden');
      setTimeout(() => {
        loadingScreen.remove();
      }, 300);
    }
  }
}

// Instanciar el sistema globalmente
const notificationSystem = new NotificationSystem();

// Exportar para uso en otros scripts
if (typeof module !== 'undefined' && module.exports) {
  module.exports = NotificationSystem;
}
