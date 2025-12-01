from typing import Dict, List, Any, Union, Set, Optional
from ..utilities import helper

class MatchFilter:

    def __init__(self, hours: Optional[float] = None, start_timestamp: Optional[int] = None, end_timestamp: Optional[int] = None) -> None:
        """Inicializa el filtro de partidos.
        
        Args:
            hours: (Deprecated) Horas desde ahora
            start_timestamp: Timestamp Unix de inicio del rango
            end_timestamp: Timestamp Unix de fin del rango
        """
        if hours is not None:
            self.start_time = helper.get_actual_timestamp()
            self.end_time = self.start_time + helper.hours_to_timestamp(hours)
        elif start_timestamp is not None and end_timestamp is not None:
            self.start_time = start_timestamp
            self.end_time = end_timestamp
        else:
            raise ValueError("Debe proporcionar 'hours' o ambos 'start_timestamp' y 'end_timestamp'")

    def extract_data(self, response: Dict[str, Any]) -> List[Dict[str, Any]]:
        if not response or "data" not in response:
            raise ValueError("Respuesta inválida: no contiene 'data'")
        
        return response["data"]
        
    def filter_matches_by_time(self, matches: List[Dict[str, Any]]) -> Set[int]:
        if not matches:
            return set()
        
        selected_ids = {
            match["id"] 
            for match in matches 
            if "id" in match
            and "date_unix" in match
            and self.start_time <= match.get("date_unix", 0) <= self.end_time
            }

        return selected_ids
    
    def process(self, response: Dict[str, Any]) -> Set[int]:
        matches = self.extract_data(response)
        return self.filter_matches_by_time(matches)