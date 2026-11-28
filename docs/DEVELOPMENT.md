# Local Development Guide

## Environment Setup

1. Verify Python 3.14+ is installed.
2. Initialize virtual environment:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run migrations:
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```
5. Create platform superuser:
   ```bash
   python manage.py createsuperuser
   ```
6. Run automated test suite:
   ```bash
   python manage.py test
   ```
