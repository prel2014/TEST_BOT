import os

MODEL_NAME = 'gemma3:4b'
SECRET_KEY = 'gemma_secret_key'
CORS_ORIGINS = '*'
MAX_HTTP_BUFFER = 10 * 1024 * 1024  # 10 MB
PORT = 7000
MAX_CONCURRENT_LLM = 3
MAX_HISTORY = 10
EXCEL_OUTPUT_DIR = 'static/excels'
JPEG_QUALITY = 80
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
TEMPLATE_DIR = os.path.join(BASE_DIR, 'templates')
