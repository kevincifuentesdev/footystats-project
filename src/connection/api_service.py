"""
Módulo para realizar peticiones a endpoints específicos de la API.
"""
from ..connection.api_client import APIClient
from typing import Dict, Optional, Any
from ..utilities.helpers import Helper
import json

helper = Helper()

class APIService:
    """Servicio para realizar peticiones específicas a la API."""
    
    def __init__(self):
        """
        Inicializa el servicio con un cliente de API.
        """
        self.client = APIClient()
    
    def fetch_league_list(self, chosen_leagues_only: bool = False, country: Optional[int] = None) -> Dict[str, Any]:
        params = {
            "chosen_leagues_only": chosen_leagues_only
        }

        if country:
            params["country"] = country # type: ignore

        response = self.client.get("league-list", params)

        return helper.parsing_json(response)



