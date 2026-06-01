"""
gunicorn_config.py
=================
Production WSGI server settings. Run with:
    gunicorn -c gunicorn_config.py "app:create_app()"
"""

import os
import multiprocessing

bind = f"0.0.0.0:{os.environ.get('PORT', '8000')}"
# TensorFlow models are memory-heavy: keep worker count modest.
workers = int(os.environ.get("WEB_CONCURRENCY", min(3, multiprocessing.cpu_count())))
threads = 2
worker_class = "gthread"
timeout = 120
graceful_timeout = 30
keepalive = 5
accesslog = "-"
errorlog = "-"
loglevel = "info"
