"""
Módulo para realizar peticiones a endpoints específicos de la API.
"""
from ..connection.api_client import APIClient
from typing import Dict, Optional, Any, Union, Set, List
from ..utilities import helper
from datetime import datetime, date
import asyncio
import aiohttp

class APIService:
    """Servicio para realizar peticiones específicas a la API."""
    
    def __init__(self):
        """
        Inicializa el servicio con un cliente de API.
        """
        self.client = APIClient()
    
    def fetch_league_list(self, chosen_leagues_only: bool = False, country: Optional[int] = None) -> List[Dict[str, Any]]:
        params = {
            "chosen_leagues_only": chosen_leagues_only
        }

        if country:
            params["country"] = country # type: ignore

        try:
            response = self.client.get("league-list", params)
            data = helper.parsing_json(response)["data"]
            return data
        except (ValueError, KeyError) as e:
            raise ValueError(f"Error obteniendo lista de ligas: {str(e)}") from e
    
    def fetch_match_by_day(self, timezone: str = "America/Bogota", date: Union[date, datetime, str] = "") -> Dict[str, Any]:
        params = {
            "timezone": timezone
        }

        if date:
            params["date"] = helper.date_formatting(date)

        try:
            response = self.client.get("todays-matches", params)
            return helper.parsing_json(response)
        except ValueError as e:
            # Provide better context for empty/invalid responses
            date_str = helper.date_formatting(date) if date else "today"
            raise ValueError(f"Error obteniendo partidos para {date_str}: {str(e)}") from e
    
    async def fetch_match_by_id(self, session, match_id: int) -> Dict[str, Any]:
        """
        Obtiene los detalles de un partido específico de forma asíncrona.
        
        Args:
            session: Sesión de aiohttp
            match_id: ID del partido
            
        Returns:
            Diccionario con los datos del partido
        """
        params = {
            "match_id": match_id
        }

        data = await self.client.async_get(session, "match", params)

        return data.get("data", data)
    
    async def fetch_all_matches(self, matches_list: Set[int], max_concurrent: int = 5) -> List[Dict[str, Any]]:
        """
        Obtiene detalles de múltiples partidos de forma asíncrona.
        
        Args:
            matches_list: Set de IDs de partidos
            max_concurrent: Número máximo de peticiones simultáneas (recomendado: 5-10 para Hobby)
            
        Returns:
            Lista de diccionarios con datos de partidos válidos
        """
        sem = asyncio.Semaphore(max_concurrent)

        async def fetch_with_semaphore(session: aiohttp.ClientSession, match_id: int):
            async with sem:
                try:
                    result = await self.fetch_match_by_id(session, match_id)
                    # Small delay to respect rate limits (60-90 req/min = ~0.7-1s per request)
                    await asyncio.sleep(0.05)  # 50ms delay
                    return result
                except Exception as e:
                    print(f"Error en match_id {match_id}: {str(e)[:100]}")
                    raise
        
        connector = aiohttp.TCPConnector(
            limit=max_concurrent,
            ttl_dns_cache=300,
            force_close=False,
            enable_cleanup_closed=True
        )
        
        async with aiohttp.ClientSession(connector=connector) as session:
            tasks = [fetch_with_semaphore(session, match_id) for match_id in matches_list]
            
            print(f"Debug: Descargando {len(tasks)} partidos (máx. {max_concurrent} simultáneos)...")
            print(f"Tiempo estimado: ~{len(tasks) * 0.05 / max_concurrent:.1f} segundos")

            results = await asyncio.gather(*tasks, return_exceptions=True)

            valid_matches = []
            errors = 0
            rate_limit_errors = 0
            
            for result in results:
                if isinstance(result, Exception):
                    errors += 1
                    if "rate limit" in str(result).lower() or "429" in str(result):
                        rate_limit_errors += 1
                elif result is not None:
                    valid_matches.append(result)
            
            if errors > 0:
                error_msg = f"Se encontraron {errors} errores durante la descarga"
                if rate_limit_errors > 0:
                    error_msg += f" ({rate_limit_errors} por rate limit - reduce max_concurrent o intenta más tarde)"
                print(error_msg)
            
            return valid_matches
    
    async def fetch_matches_by_date_range(self, start_datetime: datetime, end_datetime: datetime, 
                                         max_concurrent: int = 8, 
                                         status_callback=None) -> List[Dict[str, Any]]:
        """Obtiene partidos en un rango de fechas y horas.
        
        Args:
            start_datetime: Fecha y hora de inicio
            end_datetime: Fecha y hora de fin
            max_concurrent: Máximo de peticiones simultáneas (recomendado: 5-10 para Hobby plan)
            status_callback: Función callback para actualizar estado (opcional)
            
        Returns:
            Lista de partidos válidos en el rango especificado
        """
        from ..filter import MatchFilter
        
        start_timestamp = helper.datetime_to_timestamp(start_datetime)
        end_timestamp = helper.datetime_to_timestamp(end_datetime)
        
        if status_callback:
            status_callback(f"Calculando rango de fechas...")
        
        date_range = helper.get_date_range(start_datetime, end_datetime)
        
        if status_callback:
            status_callback(f"Consultando {len(date_range)} días...")
        
        match_filter = MatchFilter(start_timestamp=start_timestamp, end_timestamp=end_timestamp)
        
        all_match_ids = set()
        
        for idx, query_date in enumerate(date_range, 1):
            if status_callback:
                status_callback(f"Obteniendo partidos del día {idx}/{len(date_range)}: {query_date}")
            
            try:
                match_by_day_response = self.fetch_match_by_day(date=query_date)
                day_matches = match_filter.process(match_by_day_response)
                all_match_ids.update(day_matches)
                print(f"Debug: Día {query_date}: {len(day_matches)} partidos en rango")
                
                # Pequeña pausa entre consultas diarias para respetar rate limits
                if idx < len(date_range):  # No esperar después de la última consulta
                    await asyncio.sleep(0.1)  # 100ms entre días
                    
            except Exception as e:
                error_str = str(e)
                if "429" in error_str or "rate limit" in error_str.lower():
                    print(f"⚠️ Rate limit alcanzado en día {query_date}. Esperando 5 segundos...")
                    await asyncio.sleep(5)
                    # Intentar una vez más
                    try:
                        match_by_day_response = self.fetch_match_by_day(date=query_date)
                        day_matches = match_filter.process(match_by_day_response)
                        all_match_ids.update(day_matches)
                        print(f"✓ Reintento exitoso para {query_date}")
                    except Exception as retry_error:
                        print(f"❌ Error en reintento para {query_date}: {retry_error}")
                else:
                    print(f"Advertencia: Error obteniendo partidos del {query_date}: {e}")
                continue
        
        if status_callback:
            status_callback(f"Descargando {len(all_match_ids)} partidos...")
        
        print(f"Debug: Total de partidos encontrados en rango: {len(all_match_ids)}")
        
        valid_matches = await self.fetch_all_matches(all_match_ids, max_concurrent=max_concurrent)
        
        filtered_matches = [
            match for match in valid_matches
            if 'date_unix' in match and start_timestamp <= match['date_unix'] <= end_timestamp
        ]
        
        print(f"Debug: Partidos después de filtrado final: {len(filtered_matches)}")
        
        return filtered_matches