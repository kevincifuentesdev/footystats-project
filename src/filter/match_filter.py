from typing import Dict, List, Optional, Any, Union, Set
from ..utilities import helper
from datetime import date, datetime

class MatchFilter:

    def __init__(self, hours: float) -> None:
        self.hours = hours
        self.max_time = helper.get_actual_timestamp() + helper.hours_to_timestamp(self.hours)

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
            and match.get("date_unix", 0) <= self.max_time
            }

        return selected_ids
    
    def process(self, response: Dict[str, Any]) -> Set[int]:
        matches = self.extract_data(response)
        return self.filter_matches_by_time(matches)