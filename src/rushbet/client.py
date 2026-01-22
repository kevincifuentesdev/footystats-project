"""
Cliente HTTP para la API de Rushbet (Kambi).
"""
from typing import Dict, Optional, Any, List
import aiohttp
import requests


class RushbetClient:
    """Cliente para conectarse a la API de Rushbet (Kambi)."""

    BASE_URL = "https://us1.offering-api.kambicdn.com/offering/v2018/rsico"
    DEFAULT_PARAMS = {
        "lang": "es_CO",
        "market": "CO",
    }
    API_TIMEOUT = 30

    def __init__(self) -> None:
        """Inicializa el cliente de Rushbet."""
        pass

    def _build_url(self, endpoint: str) -> str:
        """Construye la URL completa para un endpoint."""
        return f"{self.BASE_URL}/{endpoint}"

    def _merge_params(self, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Combina los parámetros por defecto con los proporcionados."""
        merged = self.DEFAULT_PARAMS.copy()
        if params:
            merged.update(params)
        return merged

    def get(
        self, endpoint: str, params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Realiza una petición GET síncrona.

        Args:
            endpoint: Ruta del endpoint (sin la URL base)
            params: Parámetros adicionales de la query

        Returns:
            Diccionario con la respuesta JSON
        """
        url = self._build_url(endpoint)
        request_params = self._merge_params(params)

        try:
            response = requests.get(url, params=request_params, timeout=self.API_TIMEOUT)
            response.raise_for_status()
            return response.json()

        except requests.exceptions.RequestException as e:
            print(f"\nError en la petición a {url}: {type(e).__name__}\n")
            raise

    async def async_get(
        self,
        session: aiohttp.ClientSession,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Realiza una petición GET asíncrona.

        Args:
            session: Sesión de aiohttp
            endpoint: Ruta del endpoint (sin la URL base)
            params: Parámetros adicionales de la query

        Returns:
            Diccionario con la respuesta JSON
        """
        url = self._build_url(endpoint)
        request_params = self._merge_params(params)

        try:
            timeout = aiohttp.ClientTimeout(total=self.API_TIMEOUT, connect=10)
            async with session.get(
                url, params=request_params, timeout=timeout
            ) as response:
                response.raise_for_status()
                return await response.json()

        except aiohttp.ClientResponseError as e:
            print(f"\nError en la petición a {url}: {type(e).__name__}\n")
            raise

    def get_groups(self) -> Dict[str, Any]:
        """
        Obtiene el árbol de grupos (ligas/competiciones).

        Returns:
            Diccionario con la estructura de grupos
        """
        return self.get("group.json")

    def get_league_matches(self, term_key: str, country_name: Optional[str] = None, sport_name: str = "football") -> Dict[str, Any]:
        """
        Obtiene los partidos de una liga específica.

        Args:
            term_key: Identificador de la liga (ej: 'la_liga', 'premier_league')
            country_name: Nombre del país (ej: 'spain', 'england'). None para ligas internacionales
            sport_name: Nombre del deporte (default: 'football')

        Returns:
            Diccionario con los eventos y ofertas de apuesta
        """
        if country_name:
            endpoint = f"listView/{sport_name}/{country_name}/{term_key}/all/matches.json"
        else:
            endpoint = f"listView/{sport_name}/{term_key}.json"
        return self.get(endpoint)

    def get_event_bet_offers(self, event_id: int) -> Dict[str, Any]:
        """
        Obtiene todas las ofertas de apuesta para un evento específico.

        Args:
            event_id: ID del evento/partido

        Returns:
            Diccionario con las ofertas de apuesta
        """
        endpoint = f"betoffer/event/{event_id}.json"
        return self.get(endpoint)

    async def async_get_event_bet_offers(
        self, session: aiohttp.ClientSession, event_id: int
    ) -> Dict[str, Any]:
        """
        Obtiene todas las ofertas de apuesta para un evento de forma asíncrona.

        Args:
            session: Sesión de aiohttp
            event_id: ID del evento/partido

        Returns:
            Diccionario con las ofertas de apuesta
        """
        endpoint = f"betoffer/event/{event_id}.json"
        return await self.async_get(session, endpoint)

    async def async_get_league_matches(
        self, session: aiohttp.ClientSession, term_key: str, country_name: Optional[str] = None, sport_name: str = "football"
    ) -> Dict[str, Any]:
        """
        Obtiene los partidos de una liga de forma asíncrona.

        Args:
            session: Sesión de aiohttp
            term_key: Identificador de la liga
            country_name: Nombre del país (ej: 'spain', 'england'). None para ligas internacionales
            sport_name: Nombre del deporte (default: 'football')

        Returns:
            Diccionario con los eventos y ofertas de apuesta
        """
        if country_name:
            endpoint = f"listView/{sport_name}/{country_name}/{term_key}/all/matches.json"
        else:
            endpoint = f"listView/{sport_name}/{term_key}.json"
        return await self.async_get(session, endpoint)
