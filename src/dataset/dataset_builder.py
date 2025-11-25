from ..utilities import helper
from typing import Dict, List, Optional, Union, Any
from pathlib import Path
from datetime import date, datetime
import pandas as pd
import json


class DatasetBuilder:
    
    def __init__(self):
        """Inicializa el constructor de datasets."""
        self.dataset_folder = None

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
    
    def save_raw_json(self, json_data: Union[Dict[str, Any], List[Dict[str, Any]]], date: Union[date, datetime, str]) -> Path:
        """
        Guarda los datos JSON crudos en un archivo.
        
        Args:
            json_data: Datos en formato JSON/dict o lista de dicts
            date: Fecha para el nombre del archivo
            
        Returns:
            Path al archivo guardado
            
        Raises:
            ValueError: Si no se ha configurado la carpeta de datasets
        """
        if self.dataset_folder is None:
            raise ValueError("Debe configurar la carpeta de datasets con set_dataset_folder() primero")
        
        format_date = helper.date_formatting(date)
        file_name = f"matches_raw_{format_date}.json"
        file_path = self.dataset_folder / file_name
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, indent=2, ensure_ascii=False)
        
        print(f"Debug:  JSON crudo guardado: {file_path}")
        return file_path
    
    def create_raw_csv(self, json_data: Union[Dict[str, Any], List[Dict[str, Any]]], date: Union[date, datetime, str], flatten: bool = True) -> Path:
        """
        Crea un archivo CSV con los datos de partidos.
        
        Args:
            json_data: Datos en formato JSON/dict o lista de dicts
            date: Fecha para el nombre del archivo
            flatten: Si True, aplana estructuras anidadas
            
        Returns:
            Path al archivo guardado
            
        Raises:
            ValueError: Si no se ha configurado la carpeta de datasets
        """
        if self.dataset_folder is None:
            raise ValueError("Debe configurar la carpeta de datasets con set_dataset_folder() primero")
        
        if isinstance(json_data, list):
            if flatten:
                raw_df = pd.json_normalize(json_data, sep='_', max_level=2)
            else:
                raw_df = pd.DataFrame(json_data)
        else:
            raw_df = pd.json_normalize(json_data, sep="_")
        
        format_date = helper.date_formatting(date)
        file_name = f"matches_in_{format_date}.csv"
        file_path = self.dataset_folder / file_name
        
        # UTF-8 con BOM para compatibilidad con Excel y otros programas
        raw_df.to_csv(file_path, index=False, encoding='utf-8-sig')
        
        print(f"Debug: Dataset CSV guardado: {file_path}")
        print(f"Debug: Total de registros: {len(raw_df)}")
        print(f"Debug: Columnas: {len(raw_df.columns)}")
        
        return file_path
    
    def create_dataset_without_gpt(self, json_data: List[Dict[str, Any]], date: Union[date, datetime, str]) -> Path:
        """
        Crea un CSV sin las columnas gpt_en y gpt_int, manteniendo todas las demás.
        
        Args:
            json_data: Lista de datos de partidos
            date: Fecha para el nombre del archivo
            
        Returns:
            Path al archivo guardado
        """
        if self.dataset_folder is None:
            raise ValueError("Debe configurar la carpeta de datasets con set_dataset_folder() primero")
        
        cleaned_data = []
        for match in json_data:
            match_copy = match.copy()
            match_copy.pop('gpt_en', None)
            match_copy.pop('gpt_int', None)
            cleaned_data.append(match_copy)
        
        df = pd.json_normalize(cleaned_data, sep='_', max_level=2)
        
        format_date = helper.date_formatting(date)
        file_name = f"matches_no_gpt_{format_date}.csv"
        file_path = self.dataset_folder / file_name
        
        df.to_csv(file_path, index=False, encoding='utf-8-sig')
        
        print(f"Debug: Dataset sin GPT guardado: {file_path}")
        print(f"Debug: Total de registros: {len(df)}")
        print(f"Debug: Columnas: {len(df.columns)}")
        print(f"Debug: Columnas excluidas: gpt_en, gpt_int")
        
        return file_path