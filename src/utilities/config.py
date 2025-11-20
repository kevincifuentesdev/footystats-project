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

    def build_endpoint_url(self, endpoint: str) -> str:
        return self.get_base_url() + endpoint
    
    def get_api_key(self) -> str:
        API_KEY = os.getenv("API_KEY", "")

        if not API_KEY:
            raise ValueError("No se encuentra la API_KEY en el archivo .env")
        return API_KEY