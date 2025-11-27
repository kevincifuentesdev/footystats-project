from src.connection import api_request
from src.utilities import helper
from src.filter import MatchFilter
from src.dataset import DatasetBuilder
import asyncio
import time
import tkinter as tk
from tkinter import filedialog


def select_folder_dialog() -> str:
    """
    Abre un diálogo para seleccionar carpeta.
    
    Returns:
        Ruta de la carpeta seleccionada
    """
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    
    folder_path = filedialog.askdirectory(
        title="Seleccione la carpeta donde guardar los datasets",
        initialdir="~"
    )
    
    root.destroy()
    
    if not folder_path:
        raise ValueError("No se seleccionó ninguna carpeta")
    
    return folder_path


async def main():
    """Función principal asíncrona."""
    
    USER_HOURS = float(input("Indique la cantidad de horas: "))
    USER_DATE = helper.add_hours_to_date(USER_HOURS)
    
    print("\nSeleccione la carpeta donde guardar los datasets...")
    try:
        dataset_folder = select_folder_dialog()
    except ValueError as e:
        print(f"Error: {e}")
        return None
    
    builder = DatasetBuilder()
    builder.set_dataset_folder(dataset_folder)
    
    start_time = time.time()
    
    print("\nObteniendo lista de partidos...")
    match_filter = MatchFilter(USER_HOURS)
    match_by_day_response = api_request.fetch_match_by_day(date=USER_DATE)

    matches_id = match_filter.process(match_by_day_response)
    print(f"Debug: Encontrados {len(matches_id)} partidos para descargar.")
    
    valid_matches = await api_request.fetch_all_matches(matches_id, max_concurrent=25)
    
    elapsed = time.time() - start_time
    print(f"\nDebug: Completado en {elapsed:.2f} segundos")
    print(f"Debug: Descargados {len(valid_matches)} partidos válidos")
    
    print("\n=== Generando datasets ===")
    
    json_path = builder.save_raw_json(valid_matches, USER_DATE)
    
    dataset_columns = [
        'league_name',
        'match_date',
        'home_name',
        'away_name',
        'season',
        'odds_ft_1',
        'odds_ft_x',
        'odds_ft_2',
        'odds_ft_over05',
        'odds_ft_over15',
        'odds_ft_over25',
        'odds_ft_over35',
        'odds_ft_under05',
        'odds_ft_under15',
        'odds_ft_under25',
        'odds_ft_under35',
        'odds_btts_yes',
        'odds_btts_no',
        'odds_team_a_cs_yes',
        'odds_team_a_cs_no',
        'odds_team_b_cs_yes',
        'odds_team_b_cs_no',
        'odds_doublechance_1x',
        'odds_doublechance_12',
        'odds_doublechance_x2',
        'odds_1st_half_result_1',
        'odds_1st_half_result_x',
        'odds_1st_half_result_2',
        'odds_2nd_half_result_1',
        'odds_2nd_half_result_x',
        'odds_2nd_half_result_2',
        'odds_dnb_1',
        'odds_dnb_2',
        'btts_potential',
        'btts_fhg_potential',
        'btts_2hg_potential',
        'o45_potential',
        'o35_potential',
        'o25_potential',
        'o15_potential',
        'o05_potential',
        'o15HT_potential',
        'o05HT_potential',
        'o05_2H_potential',
        'o15_2H_potential',
        'corners_potential',
        'offsides_potential',
        'cards_potential',
        'avg_potential',
        'u45_potential',
        'u35_potential',
        'u25_potential',
        'u15_potential',
        'u05_potential',
        'corners_o85_potential',
        'corners_o95_potential',
        'corners_o105_potential'
    ]
    
    csv_path = builder.create_custom_dataset(
        json_data=valid_matches,
        columns=dataset_columns,
        date=USER_DATE,
        file_suffix='custom',
        add_league_name=True,
        convert_timestamp=True
    )
    
    print("\n=== Archivos generados ===")
    print(f"JSON crudo: {json_path}")
    print(f"CSV personalizado: {csv_path}")
    print("\nDebug: Proceso completado exitosamente")
    
    return valid_matches


if __name__ == "__main__":
    matches = asyncio.run(main())
