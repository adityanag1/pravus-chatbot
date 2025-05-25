import os
from dotenv import load_dotenv

# Load environment variables from .env file if present
load_dotenv()

# API Keys
DEEPSEEK_API_KEY = os.environ.get('DEEPSEEK_API_KEY', 'sk-40aacdae7a614d5882e6fb17b6c7b408')
DEEPSEEK_API_BASE = os.environ.get('DEEPSEEK_API_BASE', 'https://api.deepseek.com/v1')

# OpenAI Configuration (Required)
OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY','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')
OPENAI_EMBEDDING_MODEL = os.environ.get('OPENAI_EMBEDDING_MODEL', 'text-embedding-3-small')  # Cost-effective option
OPENAI_EMBEDDING_DIMENSIONS = int(os.environ.get('OPENAI_EMBEDDING_DIMENSIONS', 1536))  # Default for text-embedding-3-small

# Vector DB settings
VECTOR_DB_PATH = os.environ.get('VECTOR_DB_PATH', './vector_db')

# Upload settings
UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER', './uploads')
MAX_CONTENT_LENGTH = int(os.environ.get('MAX_CONTENT_LENGTH', 16 * 1024 * 1024))  # Default 16MB

# Manual metadata structure
MANUAL_FIELDS = ['brand', 'model', 'product_type', 'year', 'language']

# Default LLM parameters
# Using Deepseek API model
DEFAULT_LLM_MODEL = "deepseek-chat"
DEFAULT_LLM_TEMPERATURE = 0.3
DEFAULT_LLM_MAX_TOKENS = 500

# Enable model quantization for faster inference with less memory
ENABLE_MODEL_QUANTIZATION = True

# Default RAG parameters
DEFAULT_CHUNK_SIZE = 1000
DEFAULT_CHUNK_OVERLAP = 200
DEFAULT_TOP_K = 4 