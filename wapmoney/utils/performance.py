"""
Utilidades de rendimiento para optimización de queries y caché.
"""
from functools import wraps
from datetime import datetime, timedelta
from flask_caching import Cache

cache = Cache()

def paginate_query(query, page=1, per_page=20):
    """
    Paginación eficiente para queries.
    
    Args:
        query: SQLAlchemy query object
        page: número de página (1-indexed)
        per_page: registros por página
        
    Returns:
        Tuple (items, total, pages)
    """
    if page < 1:
        page = 1
    if per_page < 1:
        per_page = 20
    if per_page > 100:
        per_page = 100  # Limitar para evitar abusos
    
    paginated = query.paginate(page=page, per_page=per_page, error_out=False)
    return {
        'items': paginated.items,
        'total': paginated.total,
        'pages': paginated.pages,
        'has_next': paginated.has_next,
        'has_prev': paginated.has_prev,
        'page': page,
        'per_page': per_page,
    }


def cached_query(timeout=300):
    """
    Decorador para cachear queries basadas en parámetros.
    
    Args:
        timeout: segundos de caché
    """
    def decorator(func):
        @wraps(func)
        def wrapped(*args, **kwargs):
            # Crear clave de caché basado en función y argumentos
            cache_key = f"{func.__name__}_{str(args)}_{str(kwargs)}"
            result = cache.get(cache_key)
            if result is None:
                result = func(*args, **kwargs)
                cache.set(cache_key, result, timeout=timeout)
            return result
        return wrapped
    return decorator


def eager_load_relations(query, *relations):
    """
    Cargar relaciones eager para evitar N+1 queries.
    
    Args:
        query: SQLAlchemy query
        relations: nombres de relaciones a cargar
        
    Returns:
        Query con 'joinedload'
    """
    from sqlalchemy.orm import joinedload
    
    for relation in relations:
        query = query.options(joinedload(relation))
    return query


def bulk_insert(session, objects, batch_size=1000):
    """
    Inserción en lotes para mejor rendimiento.
    
    Args:
        session: SQLAlchemy session
        objects: lista de objetos a insertar
        batch_size: objetos por lote
    """
    for i in range(0, len(objects), batch_size):
        batch = objects[i:i + batch_size]
        session.add_all(batch)
        session.commit()


class RateLimiter:
    """Control de tasa de solicitudes simple en memoria."""
    
    def __init__(self, max_requests=100, window=60):
        """
        Args:
            max_requests: máximo de solicitudes
            window: ventana en segundos
        """
        self.max_requests = max_requests
        self.window = window
        self.requests = {}
    
    def is_allowed(self, identifier):
        """Verificar si una solicitud es permitida."""
        now = datetime.utcnow()
        
        if identifier not in self.requests:
            self.requests[identifier] = []
        
        # Limpiar solicitudes antiguas
        self.requests[identifier] = [
            req_time for req_time in self.requests[identifier]
            if (now - req_time).total_seconds() < self.window
        ]
        
        # Verificar límite
        if len(self.requests[identifier]) >= self.max_requests:
            return False
        
        self.requests[identifier].append(now)
        return True
