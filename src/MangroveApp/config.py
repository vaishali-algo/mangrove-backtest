import os
from dotenv import load_dotenv
from datetime import timedelta

load_dotenv()

class Config:
    STRATEGIES_DIR = os.getenv("USER_STRATEGIES_DIRECTORY")
    # Add other defaults from main.py params if needed

    # Flask settings
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'


    # JWT settings
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY') or 'jwt-secret-change-in-production'
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)

    # API Keys
    COINAPI_KEY = os.environ.get('COINAPI_KEY')
    OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')

    # Directory paths for AI Copilot components
    CONTEXT_DIR_PATH = os.getenv("CONTEXT_DIR_PATH", "src/MangroveApp/domains/ai_copilot/context")
    PROMPTS_DIR_PATH = os.getenv("PROMPTS_DIR_PATH", "src/MangroveApp/domains/ai_copilot/prompts")
    AGENTIC_DIR_PATH = os.getenv("AGENTIC_DIR_PATH", "src/MangroveApp/domains/ai_copilot/agentic")
    INDICATORS_DIR_PATH = os.getenv("INDICATORS_DIR_PATH", "src/MangroveApp/domains/indicators")

    # API Configuration
    API_BASE_ROUTE = os.getenv("API_BASE_ROUTE", "/api/v1/")

    # Logging Configuration
    ENVIRONMENT = os.getenv("ENVIRONMENT", os.getenv("FLASK_ENV", "production"))
    
    # Log levels per environment (can be overridden by LOGGING_LEVEL)
    LOG_LEVEL_BY_ENV = {
        "development": "DEBUG",
        "dev": "DEBUG",
        "test": "WARNING",
        "testing": "WARNING",
        "production": "INFO",
        "prod": "INFO",
    }
    DEFAULT_LOG_LEVEL = LOG_LEVEL_BY_ENV.get(ENVIRONMENT, "INFO")
    
    LOGGING_LEVEL = os.getenv("LOGGING_LEVEL", DEFAULT_LOG_LEVEL)
    LOG_TO_FILE = os.getenv("LOG_TO_FILE", "false").lower() == "true"
    LOG_FILE_PATH = os.getenv("LOG_FILE_PATH", "logs/app.log")
    LOG_TO_CLOUD = os.getenv("LOG_TO_CLOUD", "false").lower() == "true"
    
    # Log Rotation Configuration
    LOG_ROTATION_SIZE_MB = int(os.getenv("LOG_ROTATION_SIZE_MB", "100"))
    LOG_ROTATION_BACKUP_COUNT = int(os.getenv("LOG_ROTATION_BACKUP_COUNT", "5"))
    LOG_ROTATION_WHEN = os.getenv("LOG_ROTATION_WHEN")  # None for size-based, or 'midnight', 'D', 'H' for time-based


# class DevelopmentConfig(Config):
#     DEBUG = True
#     TESTING = False
#
#
# class ProductionConfig(Config):
#     DEBUG = False
#     TESTING = False
#
#
# class TestingConfig(Config):
#     TESTING = True
#     SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
