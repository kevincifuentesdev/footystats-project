"""
Módulo para realizar peticiones a endpoints específicos de la API.
"""
from ..connection.api_client import APIClient
from typing import Dict, Optional, Any, Union
from ..utilities.helpers import Helper
from datetime import datetime, date
import json
import requests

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
    
    def fetch_match_by_day(self, timezone: str = "America/Bogota", date: Union[date, datetime, str] = "") -> Dict[str, Any]:
        params = {
            "timezone": timezone
        }

        if date:
            params["date"] = helper.date_formatting(date)

        response = self.client.get("todays-matches", params)

        return helper.parsing_json(response)
    
    def fetch_match_by_id(self, match_id: int) -> Dict[str, Any]:
        params = {
            "match_id": match_id
        }

        response = self.client.get("match", params)
        
        return helper.parsing_json(response)