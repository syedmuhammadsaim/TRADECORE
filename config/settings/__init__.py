"""Settings selector based on environment"""
import os
from dotenv import load_dotenv

load_dotenv()

env = os.getenv('APP_ENV', 'development').lower()
if env == 'production':
    from .production import *
else:
    from .local import *
