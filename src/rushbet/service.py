"""
Servicio para interactuar con la API de Rushbet.
"""
from typing import Dict, List, Optional, Any, Set
from datetime import datetime, date
import asyncio
import aiohttp
import pytz

from .client import RushbetClient
from .models import (
    RushbetMatch,
    RushbetGroup,
    RushbetOddsData,
    RushbetBetOffer,
)


class RushbetService:
    """Servicio para obtener datos de la API de Rushbet."""

    TIMEZONE = pytz.timezone("America/Bogota")

    def __init__(self) -> None:
        """Inicializa el servicio con un cliente de Rushbet."""
        self.client = RushbetClient()
        self._groups_cache: Optional[RushbetGroup] = None

    def fetch_groups(self, use_cache: bool = True) -> RushbetGroup:
        """
        Obtiene la estructura de grupos (ligas/competiciones).

        Args:
            use_cache: Si se debe usar el caché

        Returns:
            Estructura de grupos como RushbetGroup
        """
        if use_cache and self._groups_cache is not None:
            return self._groups_cache

        response = self.client.get_groups()
        group_data = response.get("group", {})
        self._groups_cache = RushbetGroup.from_api_response(group_data)
        return self._groups_cache

    def get_football_groups(self) -> Optional[RushbetGroup]:
        """
        Obtiene solo los grupos de fútbol.

        Returns:
            Grupo de fútbol o None si no se encuentra
        """
        root = self.fetch_groups()
        return root.find_league_by_term_key("football")

    def get_available_leagues(self) -> List[RushbetGroup]:
        """
        Obtiene todas las ligas de fútbol disponibles.

        Returns:
            Lista de ligas disponibles
        """
        football = self.get_football_groups()
        if football:
            return football.get_all_leagues()
        return []

    def fetch_league_matches(self, term_key: str, country_name: Optional[str] = None) -> List[RushbetMatch]:
        """
        Obtiene los partidos de una liga específica.

        Args:
            term_key: Identificador de la liga
            country_name: Nombre del país (None para ligas internacionales)

        Returns:
            Lista de partidos con sus ofertas de apuesta
        """
        response = self.client.get_league_matches(term_key, country_name)
        events_data = response.get("events", [])

        matches = [RushbetMatch.from_api_response(e) for e in events_data]
        return matches

    def fetch_event_full_odds(self, event_id: int) -> List[RushbetBetOffer]:
        """
        Obtiene todas las ofertas de apuesta para un evento.

        Args:
            event_id: ID del evento

        Returns:
            Lista de ofertas de apuesta
        """
        response = self.client.get_event_bet_offers(event_id)
        bet_offers_data = response.get("betOffers", [])

        return [RushbetBetOffer.from_api_response(bo) for bo in bet_offers_data]

    def fetch_matches_by_date(
        self, term_key: str, target_date: date, country_name: Optional[str] = None
    ) -> List[RushbetMatch]:
        """
        Obtiene los partidos de una liga filtrados por fecha.

        Args:
            term_key: Identificador de la liga
            target_date: Fecha de los partidos
            country_name: Nombre del país (None para ligas internacionales)

        Returns:
            Lista de partidos en la fecha especificada
        """
        matches = self.fetch_league_matches(term_key, country_name)

        filtered = []
        for match in matches:
            match_date = match.event.start.astimezone(self.TIMEZONE).date()
            if match_date == target_date:
                filtered.append(match)

        return filtered

    def fetch_multiple_leagues_matches(
        self, term_keys: List[str], country_map: Optional[Dict[str, Optional[str]]] = None
    ) -> Dict[str, List[RushbetMatch]]:
        """
        Obtiene los partidos de múltiples ligas.

        Args:
            term_keys: Lista de identificadores de ligas
            country_map: Mapeo de term_key -> country_name

        Returns:
            Diccionario con los partidos por liga
        """
        result: Dict[str, List[RushbetMatch]] = {}

        for term_key in term_keys:
            try:
                country_name = country_map.get(term_key) if country_map else None
                matches = self.fetch_league_matches(term_key, country_name)
                result[term_key] = matches
            except Exception as e:
                print(f"Error obteniendo partidos de {term_key}: {e}")
                result[term_key] = []

        return result

    async def async_fetch_league_matches(
        self, session: aiohttp.ClientSession, term_key: str, country_name: Optional[str] = None
    ) -> List[RushbetMatch]:
        """
        Obtiene los partidos de una liga de forma asíncrona.

        Args:
            session: Sesión de aiohttp
            term_key: Identificador de la liga
            country_name: Nombre del país (None para ligas internacionales)

        Returns:
            Lista de partidos
        """
        response = await self.client.async_get_league_matches(session, term_key, country_name)
        events_data = response.get("events", [])

        return [RushbetMatch.from_api_response(e) for e in events_data]

    async def async_fetch_event_full_odds(
        self, session: aiohttp.ClientSession, event_id: int
    ) -> List[RushbetBetOffer]:
        """
        Obtiene todas las ofertas de apuesta de un evento de forma asíncrona.

        Args:
            session: Sesión de aiohttp
            event_id: ID del evento

        Returns:
            Lista de ofertas de apuesta
        """
        response = await self.client.async_get_event_bet_offers(session, event_id)
        bet_offers_data = response.get("betOffers", [])

        return [RushbetBetOffer.from_api_response(bo) for bo in bet_offers_data]

    async def async_fetch_multiple_leagues(
        self, league_data: List[tuple[str, Optional[str]]], max_concurrent: int = 5
    ) -> Dict[str, List[RushbetMatch]]:
        """
        Obtiene los partidos de múltiples ligas de forma asíncrona.

        Args:
            league_data: Lista de tuplas (term_key, country_name)
            max_concurrent: Número máximo de peticiones simultáneas

        Returns:
            Diccionario con los partidos por liga
        """
        sem = asyncio.Semaphore(max_concurrent)

        async def fetch_with_semaphore(
            session: aiohttp.ClientSession, term_key: str, country_name: Optional[str]
        ) -> tuple[str, Optional[str], List[RushbetMatch]]:
            async with sem:
                try:
                    matches = await self.async_fetch_league_matches(session, term_key, country_name)
                    return (term_key, country_name, matches)
                except Exception as e:
                    print(f"Error obteniendo partidos de {term_key}: {e}")
                    return (term_key, country_name, [])

        connector = aiohttp.TCPConnector(
            limit=max_concurrent,
            ttl_dns_cache=300,
            force_close=False,
            enable_cleanup_closed=True,
        )

        async with aiohttp.ClientSession(connector=connector) as session:
            tasks = [fetch_with_semaphore(session, tk, country) for tk, country in league_data]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            result_dict: Dict[str, List[RushbetMatch]] = {}
            for item in results:
                if isinstance(item, Exception):
                    continue
                if isinstance(item, tuple) and len(item) == 3:
                    term_key, _country, matches = item
                    if term_key in result_dict:
                        result_dict[term_key].extend(matches)
                    else:
                        result_dict[term_key] = matches

            return result_dict

    async def async_fetch_full_odds_for_events(
        self, event_ids: Set[int], max_concurrent: int = 5
    ) -> Dict[int, List[RushbetBetOffer]]:
        """
        Obtiene las ofertas de apuesta completas para múltiples eventos.

        Args:
            event_ids: Set de IDs de eventos
            max_concurrent: Número máximo de peticiones simultáneas

        Returns:
            Diccionario con las ofertas de apuesta por evento
        """
        sem = asyncio.Semaphore(max_concurrent)

        async def fetch_with_semaphore(
            session: aiohttp.ClientSession, event_id: int
        ) -> tuple[int, List[RushbetBetOffer]]:
            async with sem:
                try:
                    offers = await self.async_fetch_event_full_odds(session, event_id)
                    return (event_id, offers)
                except Exception as e:
                    print(f"Error obteniendo ofertas del evento {event_id}: {e}")
                    return (event_id, [])

        connector = aiohttp.TCPConnector(
            limit=max_concurrent,
            ttl_dns_cache=300,
            force_close=False,
            enable_cleanup_closed=True,
        )

        async with aiohttp.ClientSession(connector=connector) as session:
            tasks = [fetch_with_semaphore(session, eid) for eid in event_ids]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            result_dict: Dict[int, List[RushbetBetOffer]] = {}
            for item in results:
                if isinstance(item, Exception):
                    continue
                if isinstance(item, tuple) and len(item) == 2:
                    event_id, offers = item
                    result_dict[event_id] = offers

            return result_dict

    def extract_odds_data(self, matches: List[RushbetMatch]) -> List[RushbetOddsData]:
        """
        Extrae los datos de cuotas de una lista de partidos.

        Args:
            matches: Lista de partidos

        Returns:
            Lista de datos de cuotas estructurados
        """
        return [RushbetOddsData.from_match(match) for match in matches]

    def find_match_by_teams(
        self,
        matches: List[RushbetMatch],
        home_team: str,
        away_team: str,
        fuzzy: bool = True,
    ) -> Optional[RushbetMatch]:
        """
        Busca un partido por nombres de equipos.

        Args:
            matches: Lista de partidos
            home_team: Nombre del equipo local
            away_team: Nombre del equipo visitante
            fuzzy: Si se debe hacer búsqueda aproximada

        Returns:
            Partido encontrado o None
        """
        home_lower = home_team.lower()
        away_lower = away_team.lower()

        for match in matches:
            match_home = match.event.home_name.lower()
            match_away = match.event.away_name.lower()

            if fuzzy:
                if (
                    home_lower in match_home or match_home in home_lower
                ) and (
                    away_lower in match_away or match_away in away_lower
                ):
                    return match
            else:
                if match_home == home_lower and match_away == away_lower:
                    return match

        return None

    def search_leagues_by_name(self, search_term: str) -> List[RushbetGroup]:
        """
        Busca ligas por nombre.

        Args:
            search_term: Término de búsqueda

        Returns:
            Lista de ligas que coinciden
        """
        all_leagues = self.get_available_leagues()
        search_lower = search_term.lower()

        return [
            league
            for league in all_leagues
            if search_lower in league.name.lower()
            or search_lower in league.english_name.lower()
        ]
