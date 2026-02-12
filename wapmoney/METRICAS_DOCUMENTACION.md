# 📊 Dashboard de Métricas en Tiempo Real - Documentación

## Descripción General

El dashboard de métricas ha sido implementado como un sistema senior-grade de monitoreo en tiempo real para la plataforma WapMoney. Proporciona visibilidad completa sobre:

- **Actividad en tiempo real**: Usuarios activos, transacciones/segundo, transacciones/minuto
- **Estadísticas de plataforma**: Usuarios totales, billeteras activas, volumen movido
- **Visualizaciones**: Gráficos de volumen horario (24h), distribución de tipos de transacciones
- **Top performers**: Los 10 usuarios más activos por volumen y cantidad de transacciones
- **Exportación**: Descarga datos en formato CSV para análisis externo

---

## Arquitectura de Métricas

```
┌─────────────────────────────────────────────────────────────────┐
│                    Dashboard Admin (Web UI)                      │
│            /admin/metrics - Template: admin_metrics.html         │
└────────────────┬────────────────────────────────────────────────┘
                 │
                 │ HTTP/JSON (AJAX)
                 ↓
┌─────────────────────────────────────────────────────────────────┐
│                   API Endpoints (Flask)                          │
│                                                                  │
│  GET /api/metrics ----------→ Datos en tiempo real (JSON)       │
│  GET /api/metrics/export ---→ Exportar CSV                      │
│  POST /api/session/register → Rastrear sesión de usuario        │
│  POST /api/transaction/record → Registrar transacción           │
└────────────────┬────────────────────────────────────────────────┘
                 │
                 ↓
┌─────────────────────────────────────────────────────────────────┐
│              MetricsCollector (utils/metrics.py)                 │
│                                                                  │
│  • Sesiones activas (tracking)                                   │
│  • Transacciones por segundo/minuto                              │
│  • Volumen total histórico                                       │
│  • Cache de cálculos (querys optimizadas a BD)                   │
└────────────────┬────────────────────────────────────────────────┘
                 │
                 ↓
         ┌───────────────────┐
         │    SQLite/BD      │
         │  (Producción:     │
         │   PostgreSQL)     │
         └───────────────────┘
```

---

## Componentes Detallados

### 1. **Backend: MetricsCollector** (`utils/metrics.py`)

Clase thread-safe que recopila y calcula métricas sin añadir overhead significativo.

#### Métodos Principales:

```python
# Rastreo de sesiones
metrics.register_session(user_id)           # Usuario se conecta
metrics.unregister_session(user_id)         # Usuario se desconecta
metrics.get_active_users_count()            # Usuarios activos

# Transacciones
metrics.record_transaction(amount, sender_id, receiver_id)
metrics.get_transactions_per_second()       # TPS
metrics.get_transactions_per_minute()       # TPM

# Estadísticas
metrics.get_platform_stats()                # Totales de plataforma
metrics.get_average_transaction_value()     # Valor promedio
metrics.get_top_users(limit=10)             # Top performers
metrics.get_hourly_volume(hours=24)         # Volumen por hora
metrics.get_transaction_types_distribution() # Tipos de TX
```

#### Características:

- ✅ **Thread-safe**: Usa `Lock()` para acceso concurrente
- ✅ **Eficiente**: Buffer circular con máx historia de 300 segundos
- ✅ **Escalable**: No retiene datos ilimitadamente (deque con maxlen)
- ✅ **Low-overhead**: Queries lazy (se ejecutan al pedir datos)

---

### 2. **Frontend: Dashboard Interactivo** (`templates/admin_metrics.html`)

Página web moderna con actualización automática cada 2 segundos.

#### Secciones:

| Sección | Descripción |
|---------|-------------|
| **KPI Cards** | 4 métricas principales en grande (usuarios activos, TPS, TPM, volumen) |
| **Stats Grid** | 4 cajas con iconos (usuarios, billeteras, transacciones, valor promedio) |
| **Charts** | Gráficos (Line/Bar) de volumen 24h + Doughnut de tipos de TX |
| **Top Users** | Tabla con los 10 usuarios más activos (ranking, email, TX, volumen) |
| **Controls** | Botones para actualizar, exportar CSV, toggle auto-refresh |

#### Visualizaciones (Chart.js):

```
Gráfico 1: Volumen por Hora (24h)
────────────────────────────────
│                          ╱╲
│                        ╱    ╲
│                      ╱        ╲
│                    ╱            ╲
│                  ╱                ╲
└──────────────────────────────────────
00h  04h  08h  12h  16h  20h  24h

Leyenda: ▓ Transacciones (eje Y)
         ─ Volumen $ (eje Y2)

Gráfico 2: Distribución de Tipos
─────────────────────────────────
    ╭─────────────────────╮
    │ Envío: 45% (púrpura)│
    │ Recarga: 30% (azul) │
    │ Pago: 20% (naranja) │
    │ Retiro: 5% (rojo)   │
    ╰─────────────────────╯
```

---

### 3. **API Endpoints**

#### `GET /api/metrics` - Obtener Métricas (JSON)

**Requerimiento**: Admin autenticado

```json
{
  "active_users": 42,
  "tx_per_second": 3,
  "tx_per_minute": 145,
  "total_volume": 1250000.50,
  "avg_transaction_value": 456.78,
  
  "platform_stats": {
    "total_users": 2850,
    "total_wallets": 5200,
    "total_transactions": 125000,
    "total_wallet_volume": 8500000.00
  },
  
  "hourly_volume": [
    {"hour": "2026-02-10 08:00", "count": 120, "volume": 65000.00},
    {"hour": "2026-02-10 09:00", "count": 145, "volume": 78500.00},
    ...
  ],
  
  "transaction_types": [
    {"type": "transfer", "count": 54000},
    {"type": "recharge", "count": 45000},
    ...
  ],
  
  "top_users": [
    {
      "email": "user1@test.com",
      "transaction_count": 850,
      "total_volume": 125000.00
    },
    ...
  ],
  
  "timestamp": "2026-02-10T14:30:45.123456"
}
```

#### `GET /api/metrics/export` - Descargar CSV

**Requerimiento**: Admin autenticado

Retorna archivo CSV con:
- Métricas generales (encabezado)
- Estadísticas de plataforma
- Top 20 usuarios con ranking

**Ejemplo de contenido:**

```csv
MÉTRICAS DE PLATAFORMA EN TIEMPO REAL
Exportado:,2026-02-10 14:30:45

ESTADÍSTICAS GENERALES
Usuarios Activos,42
Transacciones/Segundo,3
Transacciones/Minuto,145
Volumen Total,$1,250,000.50
Valor Promedio,$456.78

ESTADÍSTICAS DE PLATAFORMA
Total Usuarios,2850
Total Billeteras,5200
Total Transacciones,125000
Volumen en Billeteras,"$8,500,000.00"

TOP 20 USUARIOS MÁS ACTIVOS
Ranking,Usuario,Transacciones,Volumen Total
1,user1@test.com,850,"$125,000.00"
2,user2@test.com,720,"$98,500.00"
...
```

---

### 4. **Transacciones con Scroll**

Actualización en `templates/admin_dashboard.html`:

```html
<!-- Contenedor scrolleable con max-height fijo -->
<div class="transactions-list">
  <!-- Máximo 5-6 transacciones visibles antes de scroll -->
  <!-- max-height: 400px definido en CSS -->
  <div class="transaction-item">
    <div class="transaction-info">
      <div class="transaction-type">TRANSFER</div>
      <div class="transaction-user">De: user123 Para: user456</div>
      <div class="transaction-time">10/02/2026 14:30:45</div>
    </div>
    <div class="transaction-amount">500.00 XAF</div>
  </div>
  <!-- ... más items ... -->
</div>
```

**Estilos CSS** (`static/css/style.css`):

```css
.transactions-list {
  max-height: 400px;           /* Limita altura */
  overflow-y: auto;            /* Scroll vertical */
  border: 1px solid #border;
  border-radius: 12px;
  background: #elevated;
}

/* Scrollbar personalizado */
.transactions-list::-webkit-scrollbar {
  width: 6px;
}

.transactions-list::-webkit-scrollbar-thumb {
  background: rgba(57, 255, 20, 0.3);
  border-radius: 10px;
}
```

---

## Proceso de Prueba (Testing)

### 1. **Iniciar el Dashboard**

```bash
# Acceder como admin
http://localhost:5000/admin/metrics

# Credenciales por defecto
Email: admin@wapmoney.local
Password: admin123
```

### 2. **Funcionalidades a Verificar**

```
✅ KPI Cards se actualizan cada 2 segundos
✅ Usuarios Activos es preciso (usuario actual = 1)
✅ Transacciones/Segundo aumenta cuando hay actividad
✅ Gráficos renderean correctamente (Chart.js)
✅ Top Users muestra los usuarios correctos
✅ Botón "Exportar CSV" descarga archivo correctamente
✅ Toggle "Auto-actualizar" funciona (on/off)
```

### 3. **Generar Datos de Prueba**

```bash
# Desde terminal
python load_test_synthetic.py

# Genera:
# - 50,000 usuarios
# - 100,000+ transacciones
# - Distribución realista de tipos
```

Luego acceder a dashboard y validar:
- Métricas actualicen correctamente
- Gráficos muestren datos
- CSV exportable

---

## Integración con Sistema de Prueba de Carga

El `MetricsCollector` está integrado para registrar automáticamente:

1. **Sesiones**: Cada login registra usuario activo
2. **Transacciones**: Cada TX registra volumen y tipo
3. **Estadísticas**: Query lazy a BD (sin overhead)

### Pseudocódigo de Integración:

```python
# En endpoint de login
@app.route('/auth/login', methods=['POST'])
def login():
    # ... validar credenciales ...
    session['user_id'] = user.id
    metrics.register_session(user.id)  # ← Tracking
    return redirect(url_for('dashboard'))

# En endpoint de envío de dinero
@app.route('/send', methods=['POST'])
def send_money():
    # ... validar y procesar ...
    transaction = Transaction.create(sender, receiver, amount)
    metrics.record_transaction(amount, sender.id, receiver.id)  # ← Tracking
    metrics.invalidate_cache()  # ← Invalidar caché de stats
    return success_response()

# En logout
@app.before_request
def before_request():
    if session_expired():
        user_id = session.get('user_id')
        metrics.unregister_session(user_id)  # ← Desregistrar
```

---

## Performance y Escalabilidad

### Optimizaciones Implementadas:

| Aspecto | Solución |
|--------|----------|
| **Queries N+1** | Queries eagerly loaded, filtradas directamente en BD |
| **Caché** | Resultados cacheados hasta próxima TX |
| **Thread-safety** | Locks para acceso concurrente sin race conditions |
| **Memory** | Buffer circular (deque maxlen) evita crecimiento infinito |
| **Actualización** | AJAX polling cada 2s en lugar de WebSocket (menos overhead) |

### Números Esperados (con 50k usuarios):

```
Usuarios Simultáneos:     ~100-500
Transacciones/Segundo:    10-50
Transacciones/Minuto:     600-3000
Memoria (MetricsCollector): ~50-100 MB
Query Time (/api/metrics): <200ms
```

---

## Rutas de Acceso

| Ruta | Descripción | Acceso |
|------|-------------|--------|
| `/admin/dashboard` | Dashboard principal | Admin |
| `/admin/metrics` | **Nuevo: Dashboard de métricas** | Admin |
| `/api/metrics` | JSON con métricas | Admin (API) |
| `/api/metrics/export` | CSV exportable | Admin (API) |
| `/api/session/register` | Registrar sesión | Autenticado |
| `/api/transaction/record` | Registrar TX | Admin (interno) |

---

## Próximas Mejoras Sugeridas

1. **WebSocket en tiempo real** (vs polling AJAX)
2. **Redis para caché distribuida** (para múltiples workers)
3. **Alertas** cuando TPS supera umbral
4. **Historial persistent** de métricas en BD
5. **Roles granulares** (admin, analyst, viewer)
6. **Dashboard móvil** responsive optimizado
7. **Predicciones** con ML (trend forecasting)

---

## Diagrama de Flujo - Dashboard en Acción

```
┌─────────────────────────────────────────────────────────────┐
│ Admin accede: GET /admin/metrics                             │
│ Carga: admin_metrics.html + Chart.js                         │
└────────────────┬────────────────────────────────────────────┘
                 │
                 ↓
        ┌────────────────────┐
        │  DOMContentLoaded   │
        │  + setInterval()    │
        │  updateMetrics()    │
        │  cada 2 segundos    │
        └────────┬───────────┘
                 │
                 ↓
        ┌────────────────────────────────────┐
        │ AJAX: GET /api/metrics             │
        │ + auth header                      │
        └────────┬───────────────────────────┘
                 │
                 ↓
        ┌────────────────────────────────────┐
        │ Flask Backend:                      │
        │ metrics.get_active_users_count()   │
        │ metrics.get_transactions_per_sec() │
        │ metrics.get_platform_stats()       │
        │ ... queries a BD ...               │
        │ return JSON                        │
        └────────┬───────────────────────────┘
                 │
                 ↓
        ┌────────────────────────────────────┐
        │ JavaScript Frontend:                │
        │ • Actualiza KPI Cards              │
        │ • Redibuja gráficos (Chart.js)     │
        │ • Actualiza tabla Top Users        │
        │ • Muestra timestamp última update  │
        └────────┬───────────────────────────┘
                 │
                 ↓ (después de 2 segundos)
                 ↻ Vuelve a inicio del loop
```

---

## Conclusión

Este sistema de métricas proporciona **visibilidad completa en tiempo real** de la plataforma WapMoney, permitiendo:

- 📊 **Monitoreo**: Ver estado actual de la plataforma
- 📈 **Análisis**: Entender patrones de uso con gráficos
- 🔍 **Debugging**: Identificar cuellos de botella rápidamente
- 📥 **Exportación**: Datos para análisis externo (CSV)
- ⚡ **Performance**: Sistema optimizado para 50k+ usuarios

¡Listo para pruebas de carga y análisis de rendimiento!
