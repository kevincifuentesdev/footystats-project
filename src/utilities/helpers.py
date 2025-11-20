from typing import Dict, Any, Optional
import requests
import json

class Helper:

    def parsing_json(self, response: requests.Response) -> Dict[str, Any]:
        return response.json()