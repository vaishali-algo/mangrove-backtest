# src/MangroveApp/domains/positions/__init__.py
from flask import Blueprint

positions_bp = Blueprint('positions', __name__, url_prefix='/positions')
from .services import *