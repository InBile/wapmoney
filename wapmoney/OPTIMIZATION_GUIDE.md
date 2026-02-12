# 📋 GUÍA DE OPTIMIZACIÓN Y DEPLOYMENT PARA 50,000+ USUARIOS

## 🚀 CAMBIOS IMPLEMENTADOS

### 1. **Base de Datos**
- ✅ Añadidos índices estratégicos en todas las tablas
  - Índices simples en búsquedas frecuentes (phone, email, wap_code, role)
  - Índices compuestos para queries complejas (email+role, role+active)
  - Índices de timestamp para ordenamientos rápidos

- ✅ Configuración de pool de conexiones
  - Pool size: 20 conexiones
  - Max overflow: 40 conexiones extras
  - Pool recycle: 1 hora para evitar conexiones muertas

- ✅ Preparado para PostgreSQL (recomendado para 50k+ usuarios)
  - SQLite funciona para desarrollo
  - PostgreSQL recomendado para producción

### 2. **Rate Limiting**
- ✅ Rate limiting en endpoints críticos
  - Login: 5 intentos/minuto
  - Admin login: 3 intentos/minuto
  - Envíos de dinero: 30/minuto

- ✅ Protección contra abuso y ataques

### 3. **Caché**
- ✅ Caché integrado en current_user()
  - Reducción de queries de 1 por request a 0 en caché hit
  - TTL: 5 minutos

- ✅ Invalidación automática de caché en cambios

### 4. **Paginación**
- ✅ Admin users: paginación de 50 registros
- ✅ Límites en queries: max 10 transacciones por dashboard
- ✅ Prevención de queries n+1

### 5. **Validación y Seguridad**
- ✅ Validación de montos (límite máximo 1,000,000)
- ✅ Validación de entrada en todos los formularios
- ✅ Prevención de SQL injection con parameterización
- ✅ CSRF protección con Flask-WTF

### 6. **Concurrencia**
- ✅ Gunicorn configurado con 17 workers (8 cores)
- ✅ 4 threads por worker
- ✅ Manejo eficiente de conexiones

### 7. **Monitoreo**
- ✅ Script de carga con 50k usuarios de prueba
- ✅ Pruebas de rendimiento integradas
- ✅ Métricas: queries/segundo, usuarios/segundo

---

## 🔧 INSTALACIÓN Y CONFIGURACIÓN

### Paso 1: Instalar dependencias
```bash
pip install -r requirements.txt
```

### Paso 2: Configurar .env
```bash
cp .env.example .env
# Editar .env con tus valores
```

### Paso 3: Crear base de datos (desarrollo)
```bash
python load_test_data.py
```

Este script:
- Crea 50,000 usuarios
- Crea ~2,000 transacciones
- Crea 1,000 tickets de recarga
- Ejecuta pruebas de rendimiento

### Paso 4: Desarrollo local
```bash
python app.py
```
Accesible en http://localhost:5000

### Paso 5: Producción con Gunicorn
```bash
# Instalar Gunicorn si no está instalado
pip install gunicorn

# Ejecutar con configuración optimizada
gunicorn -c gunicorn_config.py "app:create_app()"
```

---

## 📊 CONFIGURACIÓN DE PRODUCCIÓN

### PostgreSQL (RECOMENDADO)

1. **Instalar PostgreSQL**
```bash
# En Windows, usar instalador oficial
# En Linux
sudo apt-get install postgresql postgresql-contrib
```

2. **Crear base de datos**
```sql
CREATE DATABASE wapmoney;
CREATE USER wapmoney_user WITH PASSWORD 'strong_password';
GRANT ALL PRIVILEGES ON DATABASE wapmoney TO wapmoney_user;
```

3. **Configurar .env**
```
DATABASE_URL=postgresql://wapmoney_user:strong_password@localhost:5432/wapmoney
```

4. **Instalar driver Python**
```bash
pip install psycopg2-binary
```

### Redis (PARA CACHÉ Y SESSIONS)

1. **Instalar Redis**
```bash
# macOS
brew install redis

# Linux
sudo apt-get install redis-server

# Windows: usar WSL o Docker
```

2. **Iniciar Redis**
```bash
redis-server
```

3. **Configurar .env**
```
REDIS_URL=redis://localhost:6379/0
```

---

## ⚡ RENDIMIENTO ESPERADO

Con la configuración actual:

| Métrica | Esperado |
|---------|----------|
| Queries por segundo | 1,000+ |
| Usuarios simultáneos | 500-1,000 |
| Tiempo promedio request | 50-200ms |
| Transacciones por segundo | 100+ |

### Estimaciones para 50,000 usuarios

**Tráfico normal (8 horas diarias)**
- Promedio usuarios activos: ~5,000
- Requests por segundo: ~100-200
- Transacciones por hora: ~10,000

**Picos de tráfico**
- Máximo usuarios activos: ~15,000
- Máximo requests/s: ~500
- Gunicorn con 17 workers puede manejar fácilmente

---

## 🔍 OPTIMIZACIONES ADICIONALES (Avanzado)

### 1. Load Balancer (Nginx)
```nginx
upstream wapmoney {
    server 127.0.0.1:5000;
    server 127.0.0.1:5001;
    server 127.0.0.1:5002;
}

server {
    listen 80;
    server_name wapmoney.local;
    
    location / {
        proxy_pass http://wapmoney;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### 2. CDN para archivos estáticos
- Servir `/static` desde CDN (CloudFront, Cloudflare)
- Reducir carga en servidor principal

### 3. Base de datos
- Replicación PostgreSQL
- Backup automático (WAL archiving)
- Monitoreo con pg_stat_statements

### 4. Async/Await (Futuro)
- Cambiar a Gunicorn async workers (gevent/asyncio)
- Reescribir Flask a FastAPI/Starlette si es necesario

---

## 📈 MONITOREO Y ALERTAS

### Métricas clave a monitorear:
1. **CPU**: < 80%
2. **Memoria**: < 85%
3. **Disk I/O**: < 100ms de latencia
4. **Database connections**: < pool_size
5. **Response time**: < 1 segundo (p95)
6. **Error rate**: < 0.5%

### Tools recomendados:
- **New Relic** o **DataDog**: Application Performance Monitoring
- **Prometheus** + **Grafana**: Métricas y dashboards
- **ELK Stack**: Logs centralizados
- **PagerDuty**: Alertas críticas

---

## 🛡️ SEGURIDAD

### Checklist:
- [ ] SECRET_KEY cambiado en producción
- [ ] HTTPS/SSL habilitado
- [ ] Database password fuerte
- [ ] Rate limiting activo
- [ ] SQL injection protección (ORM)
- [ ] CORS configurado correctamente
- [ ] Session timeout: 30 min
- [ ] Password hashing: bcrypt (versión actual)

### Headers de seguridad recomendados:
```python
@app.after_request
def set_security_headers(response):
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Strict-Transport-Security'] = 'max-age=31536000'
    return response
```

---

## 🐛 TROUBLESHOOTING

### Problema: "Too many connections"
**Solución**: Aumentar `pool_size` en config.py

### Problema: Lentitud en dashboards
**Solución**: Activar Redis caché en .env

### Problema: Memory leak en workers
**Solución**: Reducir `max_requests` en gunicorn_config.py

### Problema: 50% CPU pero bajo rendimiento
**Solución**: Revisar query logs con `EXPLAIN ANALYZE`

---

## 📚 RECURSOS

- [Flask Documentation](https://flask.palletsprojects.com/)
- [SQLAlchemy ORM](https://docs.sqlalchemy.org/)
- [Gunicorn Configuration](https://docs.gunicorn.org/)
- [PostgreSQL Performance](https://www.postgresql.org/docs/current/performance.html)
- [Redis Documentation](https://redis.io/documentation)

---

## ✅ PRÓXIMOS PASOS

1. **Testing de carga**: `python load_test_data.py` y usar Apache JMeter
2. **Profiling**: Identificar bottlenecks con `py-spy` o `cProfile`
3. **Optimization loops**: Medir, identificar, optimizar, repetir
4. **Auto-scaling**: Docker + Kubernetes para escalabilidad automática

---

**Última actualización**: Febrero 2026
**Versión**: 1.0 - Production Ready para 50,000+ usuarios
