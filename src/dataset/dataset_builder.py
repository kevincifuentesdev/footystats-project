from ..utilities import helper
from ..connection import api_request
from ..fixture_analysis.generator import generate_fixture_analysis_from_dict
from typing import Dict, List, Optional, Union, Any
from pathlib import Path
from datetime import date, datetime
import pandas as pd
import json


class DatasetBuilder:
    
    def __init__(self, league_map: Optional[Dict[int, str]] = None, country_map: Optional[Dict[int, str]] = None):
        """Inicializa el constructor de datasets.
        
        Args:
            league_map: Diccionario que mapea competition_id a nombre de liga.
                       Si no se proporciona, se carga automáticamente.
            country_map: Diccionario que mapea competition_id a país.
                        Si no se proporciona, se carga automáticamente.
        """
        self.dataset_folder = None
        if league_map is None or country_map is None:
            league_data = api_request.fetch_league_list(True)
            self.league_map, self.country_map = helper.map_league_seasons_with_country(league_data)
        else:
            self.league_map = league_map
            self.country_map = country_map

    def set_dataset_folder(self, file_path: str) -> None:
        """
        Configura la ruta donde se guardará el dataset.
        
        Args:
            file_path: Ruta absoluta o relativa donde guardar el dataset
            
        Raises:
            ValueError: Si la ruta no es válida o no se puede crear
        """
        try:
            folder_path = Path(file_path).expanduser().resolve()
            
            folder_path.mkdir(parents=True, exist_ok=True)
            
            if not folder_path.is_dir():
                raise ValueError(f"La ruta '{file_path}' no es un directorio válido")
            
            test_file = folder_path / ".write_test"
            try:
                test_file.touch()
                test_file.unlink()
            except PermissionError:
                raise ValueError(f"No hay permisos de escritura en '{file_path}'")
            
            self.dataset_folder = folder_path
            print(f"Debug: Dataset folder configurado: {self.dataset_folder}")
            
        except Exception as e:
            raise ValueError(f"Error al configurar la ruta del dataset: {e}")
    
    def save_raw_json(self, json_data: Union[Dict[str, Any], List[Dict[str, Any]]], date: Union[date, datetime, str], start_date: Optional[Union[date, datetime, str]] = None, end_date: Optional[Union[date, datetime, str]] = None) -> Path:
        """
        Guarda los datos JSON crudos en un archivo.
        
        Args:
            json_data: Datos en formato JSON/dict o lista de dicts
            date: Fecha para el nombre del archivo (usado solo si start_date y end_date son None)
            start_date: Fecha de inicio del rango (opcional)
            end_date: Fecha de fin del rango (opcional)
            
        Returns:
            Path al archivo guardado
            
        Raises:
            ValueError: Si no se ha configurado la carpeta de datasets
        """
        if self.dataset_folder is None:
            raise ValueError("Debe configurar la carpeta de datasets con set_dataset_folder() primero")
        
        if start_date and end_date:
            format_start = helper.date_formatting(start_date)
            format_end = helper.date_formatting(end_date)
            file_name = f"matches_raw_{format_start}_{format_end}.json"
        else:
            format_date = helper.date_formatting(date)
            file_name = f"matches_raw_{format_date}.json"
        file_path = self.dataset_folder / file_name
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, indent=2, ensure_ascii=False)
        
        print(f"Debug:  JSON crudo guardado: {file_path}")
        return file_path
    
    def save_trends_txt(self, json_data: Union[Dict[str, Any], List[Dict[str, Any]]], 
                       date: Union[date, datetime, str],
                       start_date: Optional[Union[date, datetime, str]] = None,
                       end_date: Optional[Union[date, datetime, str]] = None) -> Path:
        """
        Guarda la información de trends en archivos de texto separados por liga.
        
        Args:
            json_data: Datos JSON con información de partidos (lista de dicts)
            date: Fecha para el nombre del archivo (usado solo si start_date y end_date son None)
            start_date: Fecha de inicio del rango (opcional)
            end_date: Fecha de fin del rango (opcional)
            
        Returns:
            Path al directorio Trends donde se guardaron los archivos
            
        Raises:
            ValueError: Si no se ha configurado la carpeta de datasets
        """
        if self.dataset_folder is None:
            raise ValueError("Debe configurar la carpeta de datasets con set_dataset_folder() primero")
        
        if isinstance(json_data, dict):
            json_data = [json_data]
        
        trends_folder = self.dataset_folder / "Trends"
        trends_folder.mkdir(parents=True, exist_ok=True)
        
        format_date = helper.date_formatting(date)
        
        matches_by_league: Dict[int, List[Dict[str, Any]]] = {}
        for match in json_data:
            if 'trends' not in match or not match['trends']:
                continue
            
            competition_id = match.get('competition_id')
            if competition_id is None:
                continue
            
            if competition_id not in matches_by_league:
                matches_by_league[competition_id] = []
            matches_by_league[competition_id].append(match)
        
        created_files = []
        for competition_id, matches in matches_by_league.items():
            league_name = self.league_map.get(competition_id, 'Unknown League')
            country = self.country_map.get(competition_id, 'Unknown Country')
            
            safe_country = country.replace('/', '_').replace(' ', '_')
            safe_league = league_name.replace('/', '_').replace(' ', '_')
            
            file_name = f"{safe_country}_{safe_league}_matches_trends_{format_date}.txt"
            file_path = trends_folder / file_name
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write("=" * 80 + "\n")
                f.write(f"Country: {country} | League: {league_name}\n")
                f.write(f"Date: {format_date}\n")
                f.write("=" * 80 + "\n\n")
                
                for match in matches:
                    trends = match['trends']
                    home_name = match.get('home_name', 'Home Team')
                    away_name = match.get('away_name', 'Away Team')
                    
                    f.write("-" * 80 + "\n")
                    f.write(f"Match: {home_name} vs {away_name}\n")
                    f.write("-" * 80 + "\n\n")
                    
                    if 'home' in trends and trends['home']:
                        f.write(f"HOME ({home_name})\n")
                        f.write("~" * 40 + "\n")
                        for trend_item in trends['home']:
                            if isinstance(trend_item, list) and len(trend_item) >= 2:
                                trend_type = trend_item[0].upper()
                                f.write(f"[{trend_type}] {trend_item[1]}\n")
                        f.write("\n")
                    
                    if 'away' in trends and trends['away']:
                        f.write(f"AWAY ({away_name})\n")
                        f.write("~" * 40 + "\n")
                        for trend_item in trends['away']:
                            if isinstance(trend_item, list) and len(trend_item) >= 2:
                                trend_type = trend_item[0].upper()
                                f.write(f"[{trend_type}] {trend_item[1]}\n")
                        f.write("\n\n")
            
            created_files.append(file_name)
            print(f"Debug: Archivo de trends guardado: {file_path}")
        
        global_file_name = f"matches_trends_{format_date}.txt"
        global_file_path = trends_folder / global_file_name
        
        with open(global_file_path, 'w', encoding='utf-8') as f:
            for match in json_data:
                if 'trends' not in match or not match['trends']:
                    continue
                
                trends = match['trends']
                home_name = match.get('home_name', 'Home Team')
                away_name = match.get('away_name', 'Away Team')
                competition_id = match.get('competition_id')
                
                league_name = self.league_map.get(competition_id, 'Unknown League') if competition_id else 'Unknown League'
                country = self.country_map.get(competition_id, 'Unknown Country') if competition_id else 'Unknown Country'
                
                f.write("=" * 80 + "\n")
                f.write(f"Country: {country} | League: {league_name}\n")
                f.write(f"Match: {home_name} vs {away_name}\n")
                f.write("=" * 80 + "\n\n")
                
                if 'home' in trends and trends['home']:
                    f.write(f"HOME ({home_name})\n")
                    f.write("-" * 80 + "\n")
                    for trend_item in trends['home']:
                        if isinstance(trend_item, list) and len(trend_item) >= 2:
                            trend_type = trend_item[0].upper()
                            f.write(f"[{trend_type}] {trend_item[1]}\n")
                    f.write("\n")
                
                if 'away' in trends and trends['away']:
                    f.write(f"AWAY ({away_name})\n")
                    f.write("-" * 80 + "\n")
                    for trend_item in trends['away']:
                        if isinstance(trend_item, list) and len(trend_item) >= 2:
                            trend_type = trend_item[0].upper()
                            f.write(f"[{trend_type}] {trend_item[1]}\n")
                    f.write("\n\n")
        
        print(f"Debug: Archivo global de trends guardado: {global_file_path}")
        print(f"Debug: Total de {len(created_files)} archivos de trends por liga creados en: {trends_folder}")
        return trends_folder
    
    def save_gpt_output(self, json_data: Union[Dict[str, Any], List[Dict[str, Any]]], 
                       date: Union[date, datetime, str],
                       start_date: Optional[Union[date, datetime, str]] = None,
                       end_date: Optional[Union[date, datetime, str]] = None) -> Path:
        """Guarda la información de GPT (gpt_int['es']) en archivos de texto separados por liga.
        
        Args:
            json_data: Datos JSON con información de partidos (lista de dicts)
            date: Fecha para el nombre del archivo (usado solo si start_date y end_date son None)
            start_date: Fecha de inicio del rango (opcional)
            end_date: Fecha de fin del rango (opcional)
            
        Returns:
            Path al directorio gpt_out donde se guardaron los archivos
            
        Raises:
            ValueError: Si no se ha configurado la carpeta de datasets
        """
        if self.dataset_folder is None:
            raise ValueError("Debe configurar la carpeta de datasets con set_dataset_folder() primero")
        
        if isinstance(json_data, dict):
            json_data = [json_data]
        
        gpt_folder = self.dataset_folder / "summary"
        gpt_folder.mkdir(parents=True, exist_ok=True)
        
        format_date = helper.date_formatting(date)
        
        matches_by_league: Dict[int, List[Dict[str, Any]]] = {}
        for match in json_data:
            if 'gpt_int' not in match or not match['gpt_int'] or 'es' not in match['gpt_int']:
                continue
            
            competition_id = match.get('competition_id')
            if competition_id is None:
                continue
            
            if competition_id not in matches_by_league:
                matches_by_league[competition_id] = []
            matches_by_league[competition_id].append(match)
        
        created_files = []
        for competition_id, matches in matches_by_league.items():
            league_name = self.league_map.get(competition_id, 'Unknown_League')
            country = self.country_map.get(competition_id, 'Unknown_Country')
            
            safe_country = country.replace('/', '_').replace(' ', '_')
            safe_league = league_name.replace('/', '_').replace(' ', '_')
            
            file_name = f"summary_{safe_country}_{safe_league}_{format_date}.txt"
            file_path = gpt_folder / file_name
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write("=" * 80 + "\n")
                f.write(f"Country: {country} | League: {league_name}\n")
                f.write(f"Date: {format_date}\n")
                f.write("=" * 80 + "\n\n")
                
                for match in matches:
                    gpt_es = match['gpt_int']['es']
                    home_name = match.get('home_name', 'Home Team')
                    away_name = match.get('away_name', 'Away Team')
                    
                    f.write("-" * 80 + "\n")
                    f.write(f"Match: {home_name} vs {away_name}\n")
                    f.write("-" * 80 + "\n\n")
                    f.write(gpt_es)
                    f.write("\n\n")
            
            created_files.append(file_name)
            print(f"Debug: Archivo de GPT guardado: {file_path}")
        
        global_file_name = f"summary_global_{format_date}.txt"
        global_file_path = gpt_folder / global_file_name
        
        with open(global_file_path, 'w', encoding='utf-8') as f:
            for match in json_data:
                if 'gpt_int' not in match or not match['gpt_int'] or 'es' not in match['gpt_int']:
                    continue
                
                gpt_es = match['gpt_int']['es']
                home_name = match.get('home_name', 'Home Team')
                away_name = match.get('away_name', 'Away Team')
                competition_id = match.get('competition_id')
                
                league_name = self.league_map.get(competition_id, 'Unknown League') if competition_id else 'Unknown League'
                country = self.country_map.get(competition_id, 'Unknown Country') if competition_id else 'Unknown Country'
                
                f.write("=" * 80 + "\n")
                f.write(f"Country: {country} | League: {league_name}\n")
                f.write(f"Match: {home_name} vs {away_name}\n")
                f.write("=" * 80 + "\n\n")
                f.write(gpt_es)
                f.write("\n\n")
        
        print(f"Debug: Archivo global de GPT guardado: {global_file_path}")
        print(f"Debug: Total de {len(created_files)} archivos de GPT por liga creados en: {gpt_folder}")
        return gpt_folder
    
    def save_fixture_analysis(self, json_data: Union[Dict[str, Any], List[Dict[str, Any]]],
                              date: Union[date, datetime, str],
                              start_date: Optional[Union[date, datetime, str]] = None,
                              end_date: Optional[Union[date, datetime, str]] = None) -> Path:
        """Guarda el análisis de fixture en archivos de texto separados por liga.

        Args:
            json_data: Datos JSON con información de partidos (lista de dicts)
            date: Fecha para el nombre del archivo (usado solo si start_date y end_date son None)
            start_date: Fecha de inicio del rango (opcional)
            end_date: Fecha de fin del rango (opcional)

        Returns:
            Path al directorio fixture_analysis donde se guardaron los archivos

        Raises:
            ValueError: Si no se ha configurado la carpeta de datasets
        """
        if self.dataset_folder is None:
            raise ValueError("Debe configurar la carpeta de datasets con set_dataset_folder() primero")

        if isinstance(json_data, dict):
            json_data = [json_data]

        fixture_folder = self.dataset_folder / "fixture_analysis"
        fixture_folder.mkdir(parents=True, exist_ok=True)

        format_date = helper.date_formatting(date)

        matches_by_league: Dict[int, List[Dict[str, Any]]] = {}
        for match in json_data:
            if "h2h" not in match or not match["h2h"]:
                continue

            competition_id = match.get("competition_id")
            if competition_id is None:
                continue

            if competition_id not in matches_by_league:
                matches_by_league[competition_id] = []
            matches_by_league[competition_id].append(match)

        created_files: List[str] = []
        for competition_id, matches in matches_by_league.items():
            league_name = self.league_map.get(competition_id, "Unknown_League")
            country = self.country_map.get(competition_id, "Unknown_Country")

            safe_country = country.replace("/", "_").replace(" ", "_")
            safe_league = league_name.replace("/", "_").replace(" ", "_")

            file_name = f"{safe_country}_{safe_league}_fixture_analysis_{format_date}.txt"
            file_path = fixture_folder / file_name

            with open(file_path, "w", encoding="utf-8") as f:
                f.write("=" * 80 + "\n")
                f.write(f"Country: {country} | League: {league_name}\n")
                f.write(f"Date: {format_date}\n")
                f.write("=" * 80 + "\n\n")

                for match in matches:
                    home_name = match.get("home_name", "Home Team")
                    away_name = match.get("away_name", "Away Team")

                    f.write("-" * 80 + "\n")
                    f.write(f"Match: {home_name} vs {away_name}\n")
                    f.write("-" * 80 + "\n\n")

                    try:
                        analysis = generate_fixture_analysis_from_dict(
                            match, league_name=league_name
                        )
                        f.write(analysis)
                    except Exception as e:
                        f.write(f"[Error generando análisis: {e}]")

                    f.write("\n\n")

            created_files.append(file_name)
            print(f"Debug: Archivo de fixture analysis guardado: {file_path}")

        global_file_name = f"fixture_analysis_global_{format_date}.txt"
        global_file_path = fixture_folder / global_file_name

        with open(global_file_path, "w", encoding="utf-8") as f:
            for match in json_data:
                if "h2h" not in match or not match["h2h"]:
                    continue

                home_name = match.get("home_name", "Home Team")
                away_name = match.get("away_name", "Away Team")
                competition_id = match.get("competition_id")

                league_name = self.league_map.get(competition_id, "Unknown League") if competition_id else "Unknown League"
                country = self.country_map.get(competition_id, "Unknown Country") if competition_id else "Unknown Country"

                f.write("=" * 80 + "\n")
                f.write(f"Country: {country} | League: {league_name}\n")
                f.write(f"Match: {home_name} vs {away_name}\n")
                f.write("=" * 80 + "\n\n")

                try:
                    analysis = generate_fixture_analysis_from_dict(
                        match, league_name=league_name
                    )
                    f.write(analysis)
                except Exception as e:
                    f.write(f"[Error generando análisis: {e}]")

                f.write("\n\n")

        print(f"Debug: Archivo global de fixture analysis guardado: {global_file_path}")
        print(f"Debug: Total de {len(created_files)} archivos de fixture analysis por liga creados en: {fixture_folder}")
        return fixture_folder
    
    def enrich_btts_halftime_odds(self, json_data: Union[Dict[str, Any], List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        """Extrae odds BTTS por mitad desde odds_comparison y sobrescribe los campos que vienen en cero.

        Para cada partido, calcula el promedio de odds de 'Both Teams to Score in 1st Half' > 'Yes'
        y 'Both Teams to Score in 2nd Half' > 'Yes' desde odds_comparison, y los asigna a
        odds_btts_1st_half_yes y odds_btts_2nd_half_yes respectivamente.

        Args:
            json_data: Datos JSON con información de partidos

        Returns:
            Lista de dicts con odds BTTS por mitad actualizados
        """
        if isinstance(json_data, dict):
            json_data = [json_data]

        for match in json_data:
            odds_comparison = match.get('odds_comparison', {})
            if not odds_comparison or not isinstance(odds_comparison, dict):
                continue

            btts_1st_half = odds_comparison.get('Both Teams to Score in 1st Half', {})
            btts_1st_yes = btts_1st_half.get('Yes', {})
            if btts_1st_yes and isinstance(btts_1st_yes, dict):
                values = [float(v) for v in btts_1st_yes.values() if float(v) > 0]
                if values:
                    match['odds_btts_1st_half_yes'] = round(sum(values) / len(values), 2)

            btts_2nd_half = odds_comparison.get('Both Teams to Score in 2nd Half', {})
            btts_2nd_yes = btts_2nd_half.get('Yes', {})
            if btts_2nd_yes and isinstance(btts_2nd_yes, dict):
                values = [float(v) for v in btts_2nd_yes.values() if float(v) > 0]
                if values:
                    match['odds_btts_2nd_half_yes'] = round(sum(values) / len(values), 2)

        print(f"Debug: BTTS halftime odds enriquecidos desde odds_comparison para {len(json_data)} partidos")
        return json_data

    def flatten_json_data(self, json_data: Union[Dict[str, Any], List[Dict[str, Any]]], 
                         max_level: Optional[int] = None, 
                         separator: str = '_') -> pd.DataFrame:
        """
        Aplana estructuras JSON anidadas convirtiéndolas en un DataFrame plano.
        
        Args:
            json_data: Datos JSON que pueden contener estructuras anidadas (dict o list)
            max_level: Nivel máximo de anidación a aplanar (None = todos los niveles)
            separator: Separador para unir nombres de columnas anidadas (default: '_')
            
        Returns:
            DataFrame con todas las estructuras anidadas aplanadas
        """
        if isinstance(json_data, dict):
            json_data = [json_data]
        
        df = pd.json_normalize(
            json_data, 
            sep=separator,
            max_level=max_level
        )
        
        print(f"Debug: JSON aplanado - {len(df)} registros, {len(df.columns)} columnas")
        return df
    
    def add_league_name_column(self, df: pd.DataFrame, 
                              drop_competition_id: bool = True) -> pd.DataFrame:
        """Añade una columna 'league_name' basada en competition_id usando league_map.
        
        Args:
            df: DataFrame que contiene la columna 'competition_id'
            drop_competition_id: Si True, elimina la columna competition_id después de añadir league_name
            
        Returns:
            DataFrame con la columna 'league_name' añadida como primera columna
            
        Raises:
            ValueError: Si no existe la columna 'competition_id' en el DataFrame
        """
        if 'competition_id' not in df.columns:
            raise ValueError("El DataFrame no contiene la columna 'competition_id'")
        
        df['league_name'] = df['competition_id'].map(self.league_map)
        
        unmapped_count = df['league_name'].isna().sum()

        if unmapped_count > 0:
            unmapped_ids = df[df['league_name'].isna()]['competition_id'].unique().tolist()
            print(f"Advertencia: {unmapped_count} registros con competition_id sin mapear: {unmapped_ids}")
            df['league_name'].fillna('Unknown League', inplace=True)
        
        cols = ['league_name'] + [col for col in df.columns if col != 'league_name']
        df = df[cols]
        
        if drop_competition_id and 'competition_id' in df.columns:
            df = df.drop(columns=['competition_id'])
            print(f"Debug: Columna 'competition_id' eliminada del DataFrame")
        
        print(f"Debug: Columna 'league_name' añadida como primera columna")
        return df
    
    def convert_timestamp_to_date(self, df: pd.DataFrame, 
                                  timestamp_column: str = 'date_unix',
                                  new_column_name: str = 'match_date',
                                  drop_timestamp: bool = True) -> pd.DataFrame:
        """Convierte una columna con timestamp Unix a fecha legible usando timezone de Colombia.
        
        Args:
            df: DataFrame que contiene la columna con timestamp
            timestamp_column: Nombre de la columna con timestamp Unix (default: 'date_unix')
            new_column_name: Nombre para la nueva columna con fecha formateada (default: 'match_date')
            drop_timestamp: Si True, elimina la columna timestamp original después de la conversión
            
        Returns:
            DataFrame con la columna de fecha convertida
            
        Raises:
            ValueError: Si no existe la columna timestamp en el DataFrame
        """
        if timestamp_column not in df.columns:
            raise ValueError(f"El DataFrame no contiene la columna '{timestamp_column}'")
        
        df[new_column_name] = df[timestamp_column].apply(lambda x: helper.timestamp_to_date(x))
        
        if drop_timestamp:
            df = df.drop(columns=[timestamp_column])
            print(f"Debug: Columna '{timestamp_column}' eliminada del DataFrame")
        
        print(f"Debug: Columna '{new_column_name}' creada desde '{timestamp_column}'")
        return df
    
    def calculate_odds_probability_and_gap(self, df: pd.DataFrame, 
                                          odds_potential_mapping: Dict[str, str]) -> pd.DataFrame:
        """Calcula el porcentaje de probabilidad de los odds y el gap con los potentials.
        
        Para cada odd:
        1. Crea columna odd_{nombre}_potential = 100 / odd
        2. Crea columna gap_{nombre} = potential - odd_{nombre}_potential
        
        Args:
            df: DataFrame con columnas de odds y potentials
            odds_potential_mapping: Diccionario {nombre_columna_odd: nombre_columna_potential}
                                   Ejemplo: {'odds_ft_over05': 'o05_potential'}
            
        Returns:
            DataFrame con las nuevas columnas de probabilidad y gap añadidas
        """
        for odd_col, potential_col in odds_potential_mapping.items():
            if odd_col not in df.columns:
                print(f"Advertencia: Columna '{odd_col}' no encontrada, se omite")
                continue
            
            if potential_col not in df.columns:
                print(f"Advertencia: Columna '{potential_col}' no encontrada, se omite")
                continue
            
            odd_type = potential_col.replace('_potential', '')
            
            odd_prob_col = f"odd_{odd_type}_potential"
            gap_col = f"gap_{odd_type}"
            
            df[odd_prob_col] = df[odd_col].apply(
                lambda x: round(100 / x, 4) if x != 0 else 0
            )
            
            df[gap_col] = (df[potential_col] - df[odd_prob_col]).round(4)
            
            print(f"Debug: Creadas columnas '{odd_prob_col}' y '{gap_col}'")
        
        return df
    
    def extract_selected_columns(self, df: pd.DataFrame, 
                                columns: List[str], 
                                strict: bool = False) -> pd.DataFrame:
        """
        Extrae solo las columnas especificadas de un DataFrame.
        
        Args:
            df: DataFrame del cual extraer columnas
            columns: Lista de nombres de columnas a extraer
            strict: Si True, lanza error si alguna columna no existe.
                   Si False, solo extrae las columnas que existan (default: False)
                   
        Returns:
            DataFrame con solo las columnas seleccionadas
            
        Raises:
            ValueError: Si strict=True y alguna columna no existe
        """
        available_columns = df.columns.tolist()
        
        if strict:
            missing_columns = [col for col in columns if col not in available_columns]
            if missing_columns:
                raise ValueError(f"Columnas no encontradas: {missing_columns}")
            selected_columns = columns
        else:
            selected_columns = [col for col in columns if col in available_columns]
            missing_columns = [col for col in columns if col not in available_columns]
            
            if missing_columns:
                print(f"Advertencia: Columnas no encontradas (ignoradas): {missing_columns}")
        
        extracted_df = df[selected_columns].copy()
        
        print(f"Debug: Columnas extraídas: {len(selected_columns)} de {len(available_columns)}")
        return extracted_df
    
    def create_custom_dataset(self, json_data: Union[Dict[str, Any], List[Dict[str, Any]]], 
                            columns: List[str],
                            date: Union[date, datetime, str],
                            file_suffix: str = 'custom',
                            max_level: Optional[int] = None,
                            strict: bool = False,
                            add_league_name: bool = True,
                            convert_timestamp: bool = True,
                            calculate_odds_gap: bool = False,
                            odds_potential_mapping: Optional[Dict[str, str]] = None,
                            column_rename_mapping: Optional[Dict[str, str]] = None,
                            start_date: Optional[Union[date, datetime, str]] = None,
                            end_date: Optional[Union[date, datetime, str]] = None) -> Path:
        """
        Crea un dataset XLSX personalizado con columnas específicas a partir de JSON.
        Primero aplana el JSON, añade columna de liga, convierte timestamp, y luego extrae las columnas requeridas.
        
        Args:
            json_data: Datos JSON (puede ser dict o lista de dicts)
            columns: Lista de columnas a incluir en el dataset final
            date: Fecha para el nombre del archivo (usado solo si start_date y end_date son None)
            file_suffix: Sufijo para el nombre del archivo (default: 'custom')
            max_level: Nivel máximo de anidación a aplanar (None = todos)
            strict: Si True, falla si alguna columna no existe
            add_league_name: Si True, añade columna 'league_name' y elimina 'competition_id'
            convert_timestamp: Si True, convierte 'date_unix' a 'match_date' legible
            calculate_odds_gap: Si True, calcula probabilidades de odds y gaps
            odds_potential_mapping: Mapeo de odds a potentials para calcular gaps
            column_rename_mapping: Diccionario para renombrar columnas {nombre_original: nombre_nuevo}
            start_date: Fecha de inicio del rango (opcional)
            end_date: Fecha de fin del rango (opcional)
            
        Returns:
            Path al archivo XLSX guardado
            
        Raises:
            ValueError: Si no se ha configurado la carpeta de datasets
        """
        if self.dataset_folder is None:
            raise ValueError("Debe configurar la carpeta de datasets con set_dataset_folder() primero")
        
        json_data = self.enrich_btts_halftime_odds(json_data)
        
        flattened_df = self.flatten_json_data(json_data, max_level=max_level)
        
        if add_league_name:
            flattened_df = self.add_league_name_column(flattened_df, drop_competition_id=True)
        
        if convert_timestamp and 'date_unix' in flattened_df.columns:
            flattened_df = self.convert_timestamp_to_date(flattened_df, drop_timestamp=True)
        
        if calculate_odds_gap and odds_potential_mapping:
            flattened_df = self.calculate_odds_probability_and_gap(flattened_df, odds_potential_mapping)
        
        if column_rename_mapping:
            rename_dict = {old: new for old, new in column_rename_mapping.items() if old in flattened_df.columns}
            if rename_dict:
                flattened_df = flattened_df.rename(columns=rename_dict)
                print(f"Debug: Columnas renombradas: {rename_dict}")
        
        custom_df = self.extract_selected_columns(flattened_df, columns, strict=strict)
        
        numeric_columns = custom_df.select_dtypes(include=['float64', 'float32']).columns
        custom_df[numeric_columns] = custom_df[numeric_columns].round(4)
        
        format_date = helper.date_formatting(date)
        file_name = f"matches_{file_suffix}_{format_date}.xlsx"
        file_path = self.dataset_folder / file_name
        
        custom_df.to_excel(file_path, index=False, engine='openpyxl')
        
        print(f"Debug: Dataset personalizado guardado: {file_path}")
        print(f"Debug: Total de registros: {len(custom_df)}")
        print(f"Debug: Columnas incluidas: {list(custom_df.columns)}")
        
        return file_path