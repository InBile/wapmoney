/**
 * WapMoney Animations System
 * Maneja todas las animaciones Lottie y micro-UI del sitio
 */

class WapMoneyAnimations {
  constructor() {
    this.loadingAnimation = null;
    this.successAnimation = null;
    this.isLoading = false;
    this.init();
  }

  /**
   * Inicialización del sistema de animaciones
   */
  init() {
    // Ocultar pantalla de carga cuando el DOM está listo
    document.addEventListener('DOMContentLoaded', () => {
      this.hideLoadingScreen();
      
      // Esperar a que todas las imágenes carguen
      window.addEventListener('load', () => {
        this.hideLoadingScreen();
      });
      
      // Agregar listeners a botones para micro-animations
      this.initButtonAnimations();
    });
  }

  /**
   * Ocultar pantalla de carga suavemente
   */
  hideLoadingScreen() {
    const loadingScreen = document.getElementById('wm-initial-loading');
    if (loadingScreen) {
      // Agregar pequeño delay para asegurar que la animación se vea
      setTimeout(() => {
        loadingScreen.classList.add('wm-loading-hidden');
        // Remover del DOM después de la animación
        setTimeout(() => {
          loadingScreen.remove();
        }, 500);
      }, 500);
    }
  }

  /**
   * Inicializar animaciones de botones
   */
  initButtonAnimations() {
    const buttons = document.querySelectorAll('.wm-btn');
    buttons.forEach(btn => {
      // Agregar efecto de click
      btn.addEventListener('click', (e) => {
        // El ripple ya está en CSS, solo asegurar que se vea
        if (!btn.disabled) {
          btn.style.animation = 'none';
          // Trigger reflow
          void btn.offsetWidth;
          btn.style.animation = '';
        }
      });

      // Agregar efecto hover mejorado
      btn.addEventListener('mouseenter', () => {
        if (!btn.disabled) {
          btn.style.transform = 'translateY(-2px)';
        }
      });

      btn.addEventListener('mouseleave', () => {
        if (!btn.disabled) {
          btn.style.transform = 'translateY(0)';
        }
      });
    });
  }

  /**
   * Mostrar animación de éxito de transacción
   * @param {string} title - Título del modal
   * @param {string} message - Mensaje del modal
   * @param {number} duration - Duración antes de auto-cerrar (ms)
   */
  showSuccess(title = '¡Éxito!', message = 'Tu transacción se completó correctamente', duration = 3000) {
    const modal = document.getElementById('successModal');
    const titleEl = document.getElementById('successTitle');
    const messageEl = document.getElementById('successMessage');
    const animationContainer = document.getElementById('successAnimation');

    if (!modal) {
      console.warn('Success modal not found in DOM');
      return;
    }

    // Actualizar contenido
    titleEl.textContent = title;
    messageEl.textContent = message;

    // Limpiar animación anterior
    animationContainer.innerHTML = '';

    // Cargar animación de éxito
    if (window.lottie) {
      this.successAnimation = window.lottie.loadAnimation({
        container: animationContainer,
        renderer: 'svg',
        loop: false,
        autoplay: true,
        path: '/static/animations/success-green.json',
        rendererSettings: {
          progressiveLoad: false,
          preserveAspectRatio: 'xMidYMid meet'
        }
      });

      // Cuando la animación termina, esperar un poco y cerrar
      this.successAnimation.addEventListener('complete', () => {
        setTimeout(() => {
          this.closeSuccess();
        }, 500);
      });
    }

    // Mostrar modal
    modal.classList.add('wm-modal-open');

    // Auto-cerrar después del tiempo especificado si no tiene listener
    this.autoCloseTimer = setTimeout(() => {
      this.closeSuccess();
    }, duration);
  }

  /**
   * Cerrar modal de éxito
   */
  closeSuccess() {
    const modal = document.getElementById('successModal');
    if (modal) {
      modal.classList.remove('wm-modal-open');
    }
    if (this.autoCloseTimer) {
      clearTimeout(this.autoCloseTimer);
    }
  }

  /**
   * Mostrar/ocultar pantalla de carga personalizada
   * @param {boolean} show - true para mostrar, false para ocultar
   */
  toggleLoading(show = true) {
    let loadingScreen = document.getElementById('wm-initial-loading');
    
    if (show && !loadingScreen) {
      // Crear pantalla de carga si no existe
      loadingScreen = document.createElement('div');
      loadingScreen.id = 'wm-initial-loading';
      loadingScreen.className = 'wm-loading-screen';
      loadingScreen.innerHTML = `
        <div class="wm-loading-content">
          <div id="wm-loader-animation" class="wm-loader-animation"></div>
          <p>Cargando...</p>
        </div>
      `;
      document.body.appendChild(loadingScreen);
      
      // Inicializar animación
      if (window.lottie) {
        setTimeout(() => {
          window.lottie.loadAnimation({
            container: document.getElementById('wm-loader-animation'),
            renderer: 'svg',
            loop: true,
            autoplay: true,
            path: '/static/animations/loader-green.json'
          });
        }, 100);
      }
      
      this.isLoading = true;
    } else if (!show && loadingScreen) {
      loadingScreen.classList.add('wm-loading-hidden');
      setTimeout(() => {
        loadingScreen.remove();
      }, 500);
      this.isLoading = false;
    }
  }

  /**
   * Marcar transacción como vista
   * @param {number} transactionId - ID de la transacción
   */
  markTransactionSeen(transactionId) {
    const txItem = document.querySelector(`[data-tx-id="${transactionId}"]`);
    if (txItem) {
      txItem.classList.remove('wm-tx-unseen');
      const badge = txItem.querySelector('.wm-notification-badge');
      if (badge) {
        badge.style.animation = 'none';
        setTimeout(() => {
          badge.remove();
        }, 300);
      }
    }
  }

  /**
   * Agregar notificación visual de nueva transacción
   * @param {object} transaction - Objeto de transacción
   */
  addTransactionNotification(transaction) {
    // Agregar efecto visual
    const notification = document.createElement('div');
    notification.className = 'wm-tx-notification';
    notification.innerHTML = `
      <span class="wm-notification-badge"></span>
      Nueva transacción: ${transaction.type}
    `;
    
    // Mostrar temporalmente
    document.body.appendChild(notification);
    setTimeout(() => {
      notification.remove();
    }, 3000);
  }
}

// Inicializar cuando el script carga
const wapMoneyAnimations = new WapMoneyAnimations();

// Exponer globalmente para uso en templates
window.WapMoney = {
  showSuccess: (title, message, duration) => wapMoneyAnimations.showSuccess(title, message, duration),
  closeSuccess: () => wapMoneyAnimations.closeSuccess(),
  toggleLoading: (show) => wapMoneyAnimations.toggleLoading(show),
  markTransactionSeen: (id) => wapMoneyAnimations.markTransactionSeen(id),
  addTransactionNotification: (tx) => wapMoneyAnimations.addTransactionNotification(tx)
};
