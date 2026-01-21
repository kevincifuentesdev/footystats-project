from typing import Dict, Any, Optional, Union, List
from datetime import datetime, date, timedelta
import time
import pytz
import requests
import aiohttp
import json

class Helper:
    TIMEZONE = pytz.timezone("America/Bogota")

    def map_league_seasons(self, json_data: List[Dict[str, Any]]) -> Dict[int, str]:
        return {
            season["id"]: league["name"]
            for league in json_data
            for season in league["season"]
        }
    
    def map_league_seasons_with_country(self, json_data: List[Dict[str, Any]]) -> tuple[Dict[int, str], Dict[int, str]]:
        """Mapea competition_id a nombre de liga y país.
        
        Args:
            json_data: Datos JSON de la API league-list
            
        Returns:
            Tupla con (league_map, country_map) donde:
            - league_map: {competition_id: league_name}
            - country_map: {competition_id: country}
        """
        league_map = {}
        country_map = {}
        
        for league in json_data:
            league_country = league.get("country", "Unknown Country")
            for season in league["season"]:
                season_id = season["id"]
                league_map[season_id] = league["name"]
                country_map[season_id] = league_country
        
        return league_map, country_map
    
    def get_league_name(self, league_map: Dict[int, str], competition_id: int) -> str:
        league_name = league_map.get(competition_id, "")

        if not league_name:
            raise ValueError("No hay datos correspondientes.")
        
        return league_name

    def parsing_json(self, response: requests.Response) -> Dict[str, Any]:
        """
        Convierte la respuesta HTTP a formato JSON.
        
        Args:
            response: Respuesta de requests
            
        Returns:
            Diccionario con los datos JSON
        """
        try:
            if not response.text or response.text.strip() == "":
                raise ValueError(f"Respuesta vacía del servidor para {response.url}")
            return response.json()
        except json.JSONDecodeError as e:
            raise ValueError(
                f"Error al decodificar JSON. "
                f"La API retornó: '{response.text[:200]}...' "
                f"(Status: {response.status_code})"
            ) from e
    
    async def parsing_json_async(self, response: aiohttp.ClientResponse) -> Dict[str, Any]:
        """
        Convierte la respuesta HTTP asíncrona a formato JSON.
        
        Args:
            response: Respuesta de aiohttp
            
        Returns:
            Diccionario con los datos JSON
        """
        try:
            text = await response.text()
            if not text or text.strip() == "":
                raise ValueError(f"Respuesta vacía del servidor para {response.url}")
            return json.loads(text)
        except json.JSONDecodeError as e:
            raise ValueError(
                f"Error al decodificar JSON. "
                f"La API retornó: '{text[:200]}...' "
                f"(Status: {response.status})"
            ) from e
    
    def date_formatting(self, date_input: Union[date, datetime, str]) -> str:
        """
        Formatea una fecha al formato YYYY-MM-DD.
        
        Args:
            date_input: Fecha en formato date, datetime o string
            
        Returns:
            String con formato YYYY-MM-DD
        """
        if isinstance(date_input, str):

            try:
                date_obj = datetime.fromisoformat(date_input.replace('Z', '+00:00'))
                return date_obj.strftime('%Y-%m-%d')
            except ValueError:
                return date_input
            
        elif isinstance(date_input, datetime):
            return date_input.strftime('%Y-%m-%d')
        
        elif isinstance(date_input, date):
            return date_input.strftime('%Y-%m-%d')
        
        else:
            raise ValueError(f"Tipo de fecha no soportado: {type(date_input)}")
    
    def hours_to_days(self, hours: Union[int, float]) -> float:
        """
        Convierte horas a días.
        
        Args:
            hours: Cantidad de horas
            
        Returns:
            Cantidad de días (puede ser decimal)
        """
        if hours < 0:
            raise ValueError("Las horas no pueden ser negativas")
        return hours / 24
    
    def add_hours_to_date(self, hours: Union[int, float], date_input: Union[date, datetime, str] = datetime.now()) -> date:
        """
        Suma días a una fecha.
        
        Args:
            date_input: Fecha base
            days: Días a sumar (puede ser negativo para restar)
            
        Returns:
            Nueva fecha
        """
        days = self.hours_to_days(hours)
        
        if isinstance(date_input, str):
            out_date = datetime.fromisoformat(date_input).date()
        elif isinstance(date_input, datetime):
            out_date = date_input.date()
        else:
            out_date = date_input
        
        return out_date + timedelta(days=days)
    
    def get_actual_timestamp(self) -> int:
        return int(time.time())
    
    def hours_to_timestamp(self, hours: float) -> int:
        return int(hours * 3600)
    
    def timestamp_to_date(self, date_unix: int) -> str:
        date = datetime.fromtimestamp(date_unix, self.TIMEZONE)

        return date.strftime('%d-%m-%Y %H:%M:%S')
    
    def datetime_to_timestamp(self, dt: datetime) -> int:
        """Convierte un datetime a timestamp Unix.
        
        Args:
            dt: Datetime a convertir
            
        Returns:
            Timestamp Unix (int)
        """
        if dt.tzinfo is None:
            dt = self.TIMEZONE.localize(dt)
        return int(dt.timestamp())
    
    def get_date_range(self, start_dt: datetime, end_dt: datetime) -> List[date]:
        """Obtiene una lista de fechas entre dos datetimes.
        
        Args:
            start_dt: Datetime de inicio
            end_dt: Datetime de fin
            
        Returns:
            Lista de fechas únicas en el rango
        """
        if start_dt > end_dt:
            raise ValueError("La fecha de inicio debe ser anterior a la fecha de fin")
        
        dates = []
        current = start_dt.date()
        end_date = end_dt.date()
        
        while current <= end_date:
            dates.append(current)
            current += timedelta(days=1)
        
        return dates