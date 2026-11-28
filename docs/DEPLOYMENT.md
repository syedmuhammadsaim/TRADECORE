# Production Deployment Architecture

## Deployment Stack

- **Operating System**: Linux (Ubuntu 24.04 LTS / Debian 12)
- **WSGI Server**: Gunicorn with Gevent / Uvicorn workers
- **Reverse Proxy**: Nginx (TLS 1.3 termination, static caching, rate limiting)
- **Database**: PostgreSQL 16+ with connection pooling
- **Media Storage**: S3-compatible object storage or persistent volume with proper file permission isolation

## Environment Checklist

- `DEBUG=False`
- Generate unique 50+ character `SECRET_KEY`
- Set `ALLOWED_HOSTS` to exact domain names
- Enable `SECURE_SSL_REDIRECT=True`
- Enable `SESSION_COOKIE_SECURE=True` and `CSRF_COOKIE_SECURE=True`
