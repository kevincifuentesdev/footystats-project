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
    
    odds_potential_mapping = {
        'odds_ft_over05': 'o05_potential',
        'odds_ft_under05': 'u05_potential',
        'odds_ft_over15': 'o15_potential',
        'odds_ft_under15': 'u15_potential',
        'odds_ft_over25': 'o25_potential',
        'odds_ft_under25': 'u25_potential',
        'odds_ft_over35': 'o35_potential',
        'odds_ft_under35': 'u35_potential',
        'odds_btts_yes': 'btts_potential'
    }
    
    dataset_columns = [
        'league_name',
        'match_date',
        'home_name',
        'away_name',
        'season',
        'home_ppg',
        'away_ppg',
        'pre_match_home_ppg',
        'pre_match_away_ppg',
        'pre_match_teamA_overall_ppg',
        'pre_match_teamB_overall_ppg',
        'odds_ft_1',
        'odds_ft_x',
        'odds_ft_2',
        'odds_ft_over05',
        'odd_o05_potential',
        'o05_potential',
        'gap_o05',
        'odds_ft_under05',
        'odd_u05_potential',
        'u05_potential',
        'gap_u05',
        'odds_ft_over15',
        'odd_o15_potential',
        'o15_potential',
        'gap_o15',
        'odds_ft_under15',
        'odd_u15_potential',
        'u15_potential',
        'gap_u15',
        'odds_ft_over25',
        'odd_o25_potential',
        'o25_potential',
        'gap_o25',
        'odds_ft_under25',
        'odd_u25_potential',
        'u25_potential',
        'gap_u25',
        'odds_ft_over35',
        'odd_o35_potential',
        'o35_potential',
        'gap_o35',
        'odds_ft_under35',
        'odd_u35_potential',
        'u35_potential',
        'gap_u35',
        'o45_potential',
        'u45_potential',
        'odds_btts_yes',
        'odd_btts_potential',
        'btts_potential',
        'gap_btts',
        'odds_btts_no',
        'btts_fhg_potential',
        'btts_2hg_potential',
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
        'o15_2H_potential',
        'odds_2nd_half_result_x',
        'o05_2H_potential',
        'odds_2nd_half_result_2',
        'odds_dnb_1',
        'odds_dnb_2',
        'corners_potential',
        'corners_o85_potential',
        'corners_o95_potential',
        'corners_o105_potential',
        'offsides_potential',
        'cards_potential',
        'avg_potential'
    ]
    
    csv_path = builder.create_custom_dataset(
        json_data=valid_matches,
        columns=dataset_columns,
        date=USER_DATE,
        file_suffix='custom',
        add_league_name=True,
        convert_timestamp=True,
        calculate_odds_gap=True,
        odds_potential_mapping=odds_potential_mapping
    )
    
    print("\n=== Archivos generados ===")
    print(f"JSON crudo: {json_path}")
    print(f"CSV personalizado: {csv_path}")
    print("\nDebug: Proceso completado exitosamente")
    
    return valid_matches


if __name__ == "__main__":
    matches = asyncio.run(main())
