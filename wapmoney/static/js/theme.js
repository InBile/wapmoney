/**
 * WapMoney Theme System
 * Maneja los temas oscuro/brillante (dark/light mode)
 */

class ThemeManager {
  constructor() {
    this.THEME_KEY = 'wapmoney-theme';
    this.THEME_DARK = 'dark';
    this.THEME_LIGHT = 'light';
    this.init();
  }

  init() {
    // Cargar el tema guardado o usar el del sistema
    const savedTheme = this.getSavedTheme();
    const systemTheme = this.getSystemTheme();
    const theme = savedTheme || systemTheme;
    
    this.setTheme(theme);
    this.setupToggleButton();
    this.watchSystemTheme();
  }

  getSavedTheme() {
    return localStorage.getItem(this.THEME_KEY);
  }

  saveTheme(theme) {
    localStorage.setItem(this.THEME_KEY, theme);
  }

  getSystemTheme() {
    if (window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches) {
      return this.THEME_LIGHT;
    }
    return this.THEME_DARK;
  }

  setTheme(theme) {
    const root = document.documentElement;
    
    if (theme === this.THEME_LIGHT) {
      this.applyLightTheme(root);
    } else {
      this.applyDarkTheme(root);
    }
    
    this.saveThem(theme);
    this.updateToggleButton(theme);
  }

  applyDarkTheme(root) {
    // Variables para tema oscuro (actual)
    root.style.setProperty('--bg-dark', '#050608');
    root.style.setProperty('--bg-elevated', '#0f1117');
    root.style.setProperty('--bg-elevated-soft', '#141824');
    root.style.setProperty('--border-subtle', 'rgba(255, 255, 255, 0.08)');
    root.style.setProperty('--text-main', '#ffffff');
    root.style.setProperty('--text-muted', '#a3a7c0');
    root.style.setProperty('--primary', '#39ff14');
    root.style.setProperty('--primary-soft', 'rgba(57, 255, 20, 0.12)');
    document.documentElement.setAttribute('data-theme', 'dark');
  }

  applyLightTheme(root) {
    // Variables para tema claro/brillante
    root.style.setProperty('--bg-dark', '#f5f5f5');
    root.style.setProperty('--bg-elevated', '#ffffff');
    root.style.setProperty('--bg-elevated-soft', '#f9f9f9');
    root.style.setProperty('--border-subtle', 'rgba(0, 0, 0, 0.08)');
    root.style.setProperty('--text-main', '#0a0c16');
    root.style.setProperty('--text-muted', '#666666');
    root.style.setProperty('--primary', '#00b566');
    root.style.setProperty('--primary-soft', 'rgba(0, 181, 102, 0.12)');
    document.documentElement.setAttribute('data-theme', 'light');
  }

  setupToggleButton() {
    // Crear botón de toggle en el encabezado
    const header = document.querySelector('.wm-header-inner');
    if (!header) return;
    
    const existingButton = document.getElementById('theme-toggle-btn');
    if (existingButton) return;
    
    const themeBtn = document.createElement('button');
    themeBtn.id = 'theme-toggle-btn';
    themeBtn.className = 'wm-theme-toggle';
    themeBtn.setAttribute('aria-label', 'Cambiar tema');
    themeBtn.title = 'Cambiar tema (Oscuro/Brillante)';
    
    const currentTheme = this.getSavedTheme() || this.getSystemTheme();
    themeBtn.innerHTML = currentTheme === this.THEME_DARK 
      ? '<span class="wm-icon">☀️</span>' 
      : '<span class="wm-icon">🌙</span>';
    
    themeBtn.addEventListener('click', () => {
      const saved = this.getSavedTheme() || this.getSystemTheme();
      const newTheme = saved === this.THEME_DARK ? this.THEME_LIGHT : this.THEME_DARK;
      this.setTheme(newTheme);
      notificationSystem.showSuccess(
        newTheme === this.THEME_DARK ? 'Modo oscuro activado' : 'Modo brillante activado'
      );
    });
    
    // Insertar el botón al principio de la navegación
    header.appendChild(themeBtn);
  }

  updateToggleButton(theme) {
    const btn = document.getElementById('theme-toggle-btn');
    if (btn) {
      btn.innerHTML = theme === this.THEME_DARK 
        ? '<span class="wm-icon">☀️</span>' 
        : '<span class="wm-icon">🌙</span>';
    }
  }

  watchSystemTheme() {
    // Escuchar cambios en las preferencias del sistema
    if (window.matchMedia) {
      const darkModeQuery = window.matchMedia('(prefers-color-scheme: dark)');
      darkModeQuery.addListener((e) => {
        if (!this.getSavedTheme()) {
          const theme = e.matches ? this.THEME_DARK : this.THEME_LIGHT;
          this.setTheme(theme);
        }
      });
    }
  }

  saveTheme(theme) {
    localStorage.setItem(this.THEME_KEY, theme);
  }

  saveThem(theme) {
    localStorage.setItem(this.THEME_KEY, theme);
  }
}

// Instanciar el gestor de temas
const themeManager = new ThemeManager();
