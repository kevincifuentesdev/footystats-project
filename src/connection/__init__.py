"""
Paquete para gestionar la conexión con la API externa.
"""

from .api_service import APIService

api_request = APIService()

__all__ = ['api_request']
