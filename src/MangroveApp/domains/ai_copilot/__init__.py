from flask import Blueprint

# Define the blueprint for the ai_copilot domain
ai_copilot_bp = Blueprint('ai_copilot', __name__, url_prefix='/ai_copilot')

from .routes import *  # Imports routes.py, registering endpoints like /backtest
from .services import *