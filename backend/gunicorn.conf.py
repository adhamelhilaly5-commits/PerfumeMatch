import os

bind = f"0.0.0.0:{os.environ.get('PORT', '10000')}"
workers = 1
threads = 2
timeout = 240
graceful_timeout = 60
keepalive = 5
preload_app = False
