"""
Módulo para gestionar la conexión con la API externa.
"""
from typing import Dict, Optional, List, Any
from ..utilities import config, helper
import asyncio
import aiohttp
import requests

class APIClient:
    """Cliente para conectarse a la API de FootyStats."""
    
    def __init__(self):
        self.api_key = config.get_api_key()
        self.base_url = config.get_base_url()
        self.api_timeout = config.get_api_timeout()
    
    def get(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> requests.Response:
        api_url = self.base_url + "/" + endpoint

        request_params = {
            "key": self.api_key
        }

        if params:
            request_params.update(params)

        try:
            response = requests.get(api_url, params=request_params, timeout=self.api_timeout)
            response.raise_for_status()
            return response
        
        except requests.exceptions.RequestException as e:
            safe_url = api_url.replace(self.api_key, "***API_KEY_HIDDEN***")
            safe_message = str(e).replace(self.api_key, "***API_KEY_HIDDEN***")

            print(f"\nError en la petición a {safe_url}: {type(e).__name__}\n")
            raise type(e)(safe_message) from None
        
    async def async_get(self, session: aiohttp.ClientSession, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        api_url = self.base_url + "/" + endpoint

        request_params = {
            "key": self.api_key
        }

        if params:
            request_params.update(params)

        try:
            timeout = aiohttp.ClientTimeout(total=20, connect=5)
            async with session.get(api_url, params=request_params, timeout=timeout) as response:
                response.raise_for_status()
                data = await helper.parsing_json_async(response)
                return data
        except aiohttp.ClientResponseError as e:
            safe_url = api_url.replace(self.api_key, "***API_KEY_HIDDEN***")

            print(f"\nError en la petición a {safe_url}: {type(e).__name__}\n")
            raise