"""
Production entrypoint: `gunicorn wsgi:app`
"""
from app import app, bootstrap

bootstrap()
