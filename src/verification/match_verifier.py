"""
Módulo para verificar y auditar partidos basados en mercados y gaps.
"""

import pandas as pd
import asyncio
import aiohttp
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional, Callable
from ..connection import api_request


class MatchVerifier:
    """
    Clase para verificar partidos y generar datasets de auditoría.
    """
    
    AVAILABLE_MARKETS = {
        'o05': 'gap_o05',
        'u05': 'gap_u05',
        'o15': 'gap_o15',
        'u15': 'gap_u15',
        'o25': 'gap_o25',
        'u25': 'gap_u25',
        'o35': 'gap_o35',
        'u35': 'gap_u35',
        'o45': 'gap_o45',
        'u45': 'gap_u45',
        'btts': 'gap_btts',
        'btts_fhg': 'gap_btts_fhg',
        'btts_2hg': 'gap_btts_2hg',
        'o05HT': 'gap_o05HT',
        'o15HT': 'gap_o15HT',
        'o05_2H': 'gap_o05_2H',
        'o15_2H': 'gap_o15_2H',
        'corners_o85': 'gap_corners_o85',
        'corners_o95': 'gap_corners_o95',
        'corners_o105': 'gap_corners_o105'
    }
    
    MARKET_ODD_COLUMNS = {
        'o05': 'odd_o05_potential',
        'u05': 'odd_u05_potential',
        'o15': 'odd_o15_potential',
        'u15': 'odd_u15_potential',
        'o25': 'odd_o25_potential',
        'u25': 'odd_u25_potential',
        'o35': 'odd_o35_potential',
        'u35': 'odd_u35_potential',
        'o45': 'odd_o45_potential',
        'u45': 'odd_u45_potential',
        'btts': 'odd_btts_potential',
        'btts_fhg': 'odd_btts_fhg_potential',
        'btts_2hg': 'odd_btts_2hg_potential',
        'o05HT': 'odd_o05HT_potential',
        'o15HT': 'odd_o15HT_potential',
        'o05_2H': 'odd_o05_2H_potential',
        'o15_2H': 'odd_o15_2H_potential',
        'corners_o85': 'odd_corners_o85_potential',
        'corners_o95': 'odd_corners_o95_potential',
        'corners_o105': 'odd_corners_o105_potential'
    }
    
    MARKET_ODDS = {
        'o05': 'odds_ft_over05',
        'u05': 'odds_ft_under05',
        'o15': 'odds_ft_over15',
        'u15': 'odds_ft_under15',
        'o25': 'odds_ft_over25',
        'u25': 'odds_ft_under25',
        'o35': 'odds_ft_over35',
        'u35': 'odds_ft_under35',
        'o45': 'odds_ft_over45',
        'u45': 'odds_ft_under45',
        'btts': 'odds_btts_yes',
        'btts_fhg': 'odds_btts_1st_half_yes',
        'btts_2hg': 'odds_btts_2nd_half_yes',
        'o05HT': 'odds_1st_half_over05',
        'o15HT': 'odds_1st_half_over15',
        'o05_2H': 'odds_2nd_half_over05',
        'o15_2H': 'odds_2nd_half_over15',
        'corners_o85': 'odds_corners_over_85',
        'corners_o95': 'odds_corners_over_95',
        'corners_o105': 'odds_corners_over_105'
    }
    
    MARKET_POTENTIAL_COLUMNS = {
        'o05': 'o05_potential',
        'u05': 'u05_potential',
        'o15': 'o15_potential',
        'u15': 'u15_potential',
        'o25': 'o25_potential',
        'u25': 'u25_potential',
        'o35': 'o35_potential',
        'u35': 'u35_potential',
        'o45': 'o45_potential',
        'u45': 'u45_potential',
        'btts': 'btts_potential',
        'btts_fhg': 'btts_fhg_potential',
        'btts_2hg': 'btts_2hg_potential',
        'o05HT': 'o05HT_potential',
        'o15HT': 'o15HT_potential',
        'o05_2H': 'o05_2H_potential',
        'o15_2H': 'o15_2H_potential',
        'corners_o85': 'corners_o85_potential',
        'corners_o95': 'corners_o95_potential',
        'corners_o105': 'corners_o105_potential'
    }
    
    def __init__(self, csv_path: str):
        """
        Inicializa el verificador de partidos.
        
        Args:
            csv_path: Ruta al archivo XLSX con el dataset de partidos
        """
        self.csv_path = Path(csv_path)
        self.df = None
        self.output_folder = None
        
    def load_dataset(self) -> bool:
        """
        Carga el dataset desde el archivo XLSX.
        
        Returns:
            True si se cargó exitosamente, False en caso contrario
        """
        try:
            self.df = pd.read_excel(self.csv_path, engine='openpyxl')
            return True
        except Exception as e:
            print(f"Error al cargar el dataset: {e}")
            return False
    
    def set_output_folder(self, folder_path: str):
        """
        Establece la carpeta donde se guardará el archivo de verificación.
        
        Args:
            folder_path: Ruta a la carpeta de salida
        """
        self.output_folder = Path(folder_path)
        self.output_folder.mkdir(parents=True, exist_ok=True)
    
    def get_available_markets(self) -> List[str]:
        """
        Retorna la lista de mercados disponibles que tienen columnas GAP en el dataset.
        
        Returns:
            Lista de nombres de mercados disponibles
        """
        if self.df is None:
            return []
        
        available = []
        for market_name, gap_column in self.AVAILABLE_MARKETS.items():
            if gap_column in self.df.columns:
                available.append(market_name)
        
        return available
    
    def filter_by_gap(self, markets: List[str], min_gap: float) -> pd.DataFrame:
        """
        Filtra los partidos que cumplan con el gap mínimo en los mercados seleccionados.
        
        Args:
            markets: Lista de mercados a verificar
            min_gap: Gap mínimo requerido
            
        Returns:
            DataFrame con los partidos filtrados
        """
        if self.df is None:
            raise ValueError("Dataset no cargado. Llame a load_dataset() primero.")
        
        conditions = []
        
        for market in markets:
            gap_column = self.AVAILABLE_MARKETS.get(market)
            odd_column = self.MARKET_ODD_COLUMNS.get(market)
            
            if gap_column and gap_column in self.df.columns:
                condition = self.df[gap_column] >= min_gap
                
                if odd_column and odd_column in self.df.columns:
                    condition = condition & (self.df[odd_column] > 0)
                
                conditions.append(condition)
        
        if conditions:
            combined_condition = conditions[0]
            for condition in conditions[1:]:
                combined_condition = combined_condition | condition
            
            return self.df[combined_condition]
        
        return self.df.iloc[0:0]
    
    async def verify_match_status(
        self, 
        match_ids: List[int],
        status_callback: Optional[Callable[[str], None]] = None,
        max_concurrent: int = 25
    ) -> Dict[int, dict]:
        """
        Verifica el estado de los partidos mediante peticiones asíncronas.
        
        Args:
            match_ids: Lista de IDs de partidos a verificar
            status_callback: Función callback para actualizar el estado
            max_concurrent: Número máximo de peticiones simultáneas
            
        Returns:
            Diccionario con {match_id: match_data} solo para partidos completados
        """
        completed_matches = {}
        
        if status_callback:
            status_callback(f"Verificando estado de {len(match_ids)} partidos...")
        
        sem = asyncio.Semaphore(max_concurrent)
        
        async def fetch_with_semaphore(session: aiohttp.ClientSession, match_id: int):
            async with sem:
                try:
                    match_data = await api_request.fetch_match_by_id(session, match_id)
                    return match_id, match_data
                except Exception as e:
                    print(f"Error al verificar partido {match_id}: {e}")
                    return match_id, None
        
        connector = aiohttp.TCPConnector(
            limit=max_concurrent,
            ttl_dns_cache=300,
            force_close=False,
            enable_cleanup_closed=True
        )
        
        async with aiohttp.ClientSession(connector=connector) as session:
            tasks = [fetch_with_semaphore(session, match_id) for match_id in match_ids]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for i, result in enumerate(results):
                if isinstance(result, BaseException):
                    continue
                
                match_id, match_data = result
                
                if match_data and match_data.get('status') == 'complete':
                    completed_matches[match_id] = match_data
                
                if status_callback and (i + 1) % 10 == 0:
                    status_callback(f"Verificados {i + 1}/{len(match_ids)} partidos...")
        
        if status_callback:
            status_callback(f"Verificación completada: {len(completed_matches)} partidos completos encontrados")
        
        return completed_matches
    
    def calculate_market_indicator(
        self, 
        match_data: dict, 
        market: str
    ) -> Optional[bool]:
        """
        Calcula si el mercado fue exitoso o no basado en los resultados del partido.
        
        Args:
            match_data: Datos del partido desde la API
            market: Nombre del mercado a verificar
            
        Returns:
            True si el mercado fue exitoso, False si no, None si no se puede determinar
        """
        
        try:
            if market.startswith('o') or market.startswith('u'):
                return self._check_goals_market(match_data, market)
            elif market.startswith('btts'):
                return self._check_btts_market(match_data, market)
            elif market.startswith('corners'):
                return self._check_corners_market(match_data, market)
            
        except Exception as e:
            print(f"Error al calcular indicador para mercado {market}: {e}")
        
        return None
    
    def _check_goals_market(self, match_data: dict, market: str) -> Optional[bool]:
        """Verifica mercados de goles (over/under)."""
        if 'HT' in market:
            ht_a = match_data.get('ht_goals_team_a')
            ht_b = match_data.get('ht_goals_team_b')
            if ht_a is None or ht_b is None:
                return None
            goals = ht_a + ht_b
        elif '2H' in market:
            sh_a = match_data.get('goals_2hg_team_a')
            sh_b = match_data.get('goals_2hg_team_b')
            if sh_a is None or sh_b is None:
                return None
            goals = sh_a + sh_b
        else:
            ht_a = match_data.get('ht_goals_team_a')
            ht_b = match_data.get('ht_goals_team_b')
            sh_a = match_data.get('goals_2hg_team_a')
            sh_b = match_data.get('goals_2hg_team_b')
            if ht_a is None or ht_b is None or sh_a is None or sh_b is None:
                return None
            goals = ht_a + ht_b + sh_a + sh_b
        
        if 'o05' in market.lower():
            limit = 0.5
            is_over = True
        elif 'u05' in market.lower():
            limit = 0.5
            is_over = False
        elif 'o15' in market.lower():
            limit = 1.5
            is_over = True
        elif 'u15' in market.lower():
            limit = 1.5
            is_over = False
        elif 'o25' in market.lower():
            limit = 2.5
            is_over = True
        elif 'u25' in market.lower():
            limit = 2.5
            is_over = False
        elif 'o35' in market.lower():
            limit = 3.5
            is_over = True
        elif 'u35' in market.lower():
            limit = 3.5
            is_over = False
        elif 'o45' in market.lower():
            limit = 4.5
            is_over = True
        elif 'u45' in market.lower():
            limit = 4.5
            is_over = False
        else:
            return None
        
        if is_over:
            return goals > limit
        else:
            return goals < limit
    
    def _check_btts_market(self, match_data: dict, market: str) -> Optional[bool]:
        """Verifica mercados de ambos equipos anotan."""
        if 'fhg' in market:
            home_goals = match_data.get('ht_goals_team_a')
            away_goals = match_data.get('ht_goals_team_b')
            if home_goals is None or away_goals is None:
                return None
        elif '2hg' in market:
            home_goals = match_data.get('goals_2hg_team_a')
            away_goals = match_data.get('goals_2hg_team_b')
            if home_goals is None or away_goals is None:
                return None
        else:
            home_goals_ht = match_data.get('ht_goals_team_a')
            home_goals_sh = match_data.get('goals_2hg_team_a')
            away_goals_ht = match_data.get('ht_goals_team_b')
            away_goals_sh = match_data.get('goals_2hg_team_b')
            if home_goals_ht is None or home_goals_sh is None or away_goals_ht is None or away_goals_sh is None:
                return None
            home_goals = home_goals_ht + home_goals_sh
            away_goals = away_goals_ht + away_goals_sh
        
        return home_goals > 0 and away_goals > 0
    
    def _check_corners_market(self, match_data: dict, market: str) -> Optional[bool]:
        """Verifica mercados de corners."""
        corner_fh = match_data.get('corner_fh_count', -1)
        corner_2h = match_data.get('corner_2h_count', -1)
        
        if corner_fh == -1 or corner_2h == -1:
            return None
        
        total_corners = corner_fh + corner_2h
        
        if 'o85' in market:
            return total_corners > 8.5
        elif 'o95' in market:
            return total_corners > 9.5
        elif 'o105' in market:
            return total_corners > 10.5
        
        return None
    
    def generate_verification_dataset(
        self,
        filtered_df: pd.DataFrame,
        completed_matches: Dict[int, dict],
        markets: List[str],
        min_gap: float,
        date: Optional[datetime] = None
    ) -> Path:
        """
        Genera el dataset de verificación con los resultados.
        
        Args:
            filtered_df: DataFrame con los partidos filtrados
            completed_matches: Diccionario con los datos de partidos completados
            markets: Lista de mercados verificados
            min_gap: Gap mínimo requerido para incluir el mercado
            date: Fecha para el nombre del archivo (por defecto extrae de la columna match_date)
            
        Returns:
            Path al archivo generado
        """
        if date is None:
            if 'match_date' in filtered_df.columns and not filtered_df.empty:
                first_date_str = str(filtered_df['match_date'].iloc[0])
                try:
                    date = pd.to_datetime(first_date_str, format='%d-%m-%Y %H:%M:%S')
                except:
                    try:
                        date = pd.to_datetime(first_date_str)
                    except:
                        date = datetime.now()
            else:
                date = datetime.now()
        
        filtered_df_indexed = filtered_df.set_index('id', drop=False)
        
        rows = []
        
        for match_id, match_data in completed_matches.items():
            if match_id not in filtered_df_indexed.index:
                continue
            
            try:
                league_name = str(filtered_df_indexed.at[match_id, 'league_name'])
                country = league_name.split()[0] if league_name != 'N/A' and ' ' in league_name else 'N/A'
                match_date = str(filtered_df_indexed.at[match_id, 'match_date'])
                home_name = str(filtered_df_indexed.at[match_id, 'home_name'])
                away_name = str(filtered_df_indexed.at[match_id, 'away_name'])
            except (KeyError, AttributeError):
                continue
            
            for market in markets:
                gap_column = self.AVAILABLE_MARKETS.get(market)
                odd_column = self.MARKET_ODD_COLUMNS.get(market)
                odds_column = self.MARKET_ODDS.get(market)
                potential_column = self.MARKET_POTENTIAL_COLUMNS.get(market)
                
                if not gap_column or gap_column not in filtered_df_indexed.columns:
                    continue
                
                try:
                    gap_value = filtered_df_indexed.at[match_id, gap_column]  # type: ignore
                    
                    if pd.isna(gap_value):
                        continue
                    
                    gap_value = float(gap_value)  # type: ignore
                    
                    if gap_value < min_gap:
                        continue
                    
                    if odd_column and odd_column in filtered_df_indexed.columns:
                        odd_value = filtered_df_indexed.at[match_id, odd_column]  # type: ignore
                        if pd.isna(odd_value):
                            continue
                        
                        odd_value = float(odd_value)  # type: ignore
                        if odd_value <= 0:
                            continue
                    
                    market_odd = None
                    if odds_column and odds_column in filtered_df_indexed.columns:
                        try:
                            market_odd = filtered_df_indexed.at[match_id, odds_column]  # type: ignore
                            if not pd.isna(market_odd):
                                market_odd = float(market_odd)  # type: ignore
                            else:
                                market_odd = None
                        except (KeyError, ValueError, TypeError):
                            market_odd = None
                    
                    market_potential = None
                    if potential_column and potential_column in filtered_df_indexed.columns:
                        try:
                            market_potential = filtered_df_indexed.at[match_id, potential_column]  # type: ignore
                            if not pd.isna(market_potential):
                                market_potential = float(market_potential)  # type: ignore
                            else:
                                market_potential = None
                        except (KeyError, ValueError, TypeError):
                            market_potential = None
                    
                except (KeyError, ValueError, TypeError):
                    continue
                
                indicator = self.calculate_market_indicator(match_data, market)
                
                rows.append({
                    'country': country,
                    'league_name': league_name,
                    'match_date': match_date,
                    'home_name': home_name,
                    'away_name': away_name,
                    'market': market,
                    'odd': market_odd if market_odd is not None else 'N/A',
                    'potential': market_potential if market_potential is not None else 'N/A',
                    'market_gap': gap_value,
                    'indicator': 'Yes' if indicator else 'No' if indicator is not None else 'N/A'
                })
        
        verification_df = pd.DataFrame(rows)
        
        filename = f"match_verified_{date.strftime('%Y-%m-%d')}.xlsx"
        if self.output_folder is None:
            raise ValueError("Output folder not set. Call set_output_folder() first.")
        output_path = self.output_folder / filename
        verification_df.to_excel(output_path, index=False, engine='openpyxl')
        
        return output_path
    
    async def run_verification(
        self,
        markets: List[str],
        min_gap: float,
        status_callback: Optional[Callable[[str], None]] = None
    ) -> Path:
        """
        Ejecuta el proceso completo de verificación.
        
        Args:
            markets: Lista de mercados a verificar
            min_gap: Gap mínimo requerido
            status_callback: Función callback para actualizar el estado
            
        Returns:
            Path al archivo de verificación generado
        """
        if status_callback:
            status_callback("Filtrando partidos por gap mínimo...")
        
        filtered_df = self.filter_by_gap(markets, min_gap)
        
        if filtered_df.empty:
            raise ValueError(f"No se encontraron partidos con gap >= {min_gap}")
        
        if status_callback:
            status_callback(f"Encontrados {len(filtered_df)} partidos. Verificando estado...")
        
        match_ids = filtered_df['id'].tolist()
        
        completed_matches = await self.verify_match_status(match_ids, status_callback)
        
        if not completed_matches:
            raise ValueError("No se encontraron partidos completados")
        
        if status_callback:
            status_callback("Generando dataset de verificación...")
        
        output_path = self.generate_verification_dataset(
            filtered_df,
            completed_matches,
            markets,
            min_gap
        )
        
        if status_callback:
            status_callback(f"Verificación completada. Archivo guardado: {output_path.name}")
        
        return output_path
