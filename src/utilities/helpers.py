from typing import Dict, Any, Optional, Union
from datetime import datetime, date
import pytz
import requests
import json

class Helper:
    TIMEZONE = pytz.timezone("America/Bogota")

    def parsing_json(self, response: requests.Response) -> Dict[str, Any]:
        """
        Convierte la respuesta HTTP a formato JSON.
        
        Args:
            response: Respuesta de requests
            
        Returns:
            Diccionario con los datos JSON
        """
        return response.json()
    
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
    
    def hours_to_timestamp(self, hours: int) -> int:
        return hours * 3600
    
    def timestamp_to_date(self, date_unix: int) -> str:
        date = datetime.fromtimestamp(date_unix, self.TIMEZONE)

        return date.strftime('%d-%m-%Y %H:%M:%S')