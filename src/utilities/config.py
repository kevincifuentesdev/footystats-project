import os
from dotenv import load_dotenv

load_dotenv()

class Config:

    def get_base_url(self) -> str:
        """
        Obtiene la URL base de la API desde las variables de entorno.
        
        Returns:
            str: URL base de la API
        """
        BASE_URL = os.getenv("API_BASE_URL", "")

        if not BASE_URL:
            raise ValueError("API_BASE_URL no está configurada en el archivo .env")
        
        return BASE_URL
    
    def get_api_key(self) -> str:
        API_KEY = os.getenv("API_KEY", "")

        if not API_KEY:
            raise ValueError("No se encuentra la API_KEY en el archivo .env")
        return API_KEY

    def get_api_timeout(self) -> int:
        API_TIMEOUT = os.getenv("API_TIMEOUT", "")

        if not API_TIMEOUT:
            raise ValueError("No se encuentra API_TIMEOUT en el archivo .env")
        
        return int(API_TIMEOUT)