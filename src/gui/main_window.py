import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Any
from datetime import datetime
from tkcalendar import DateEntry
import asyncio
from pathlib import Path
import sys

_original_on_focus_out_cal = DateEntry._on_focus_out_cal  # type: ignore[attr-defined]


def _safe_on_focus_out_cal(self: DateEntry, event: Any) -> None:
    """Wrap DateEntry._on_focus_out_cal to suppress KeyError bug."""
    try:
        _original_on_focus_out_cal(self, event)
    except KeyError:
        pass


DateEntry._on_focus_out_cal = _safe_on_focus_out_cal  # type: ignore[attr-defined]

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from .graphic_window import run_wizard

from ..connection import api_request
from ..utilities import helper
from ..filter import MatchFilter
from ..dataset import DatasetBuilder, RushbetEnricher
from .verification_window import VerificationWindow
import time


class FootystatsApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Footystats Dataset")
        self.root.resizable(True, True)
        
        try:
            self.root.state('zoomed')
        except:
            try:
                self.root.attributes('-zoomed', True)
            except:
                self.root.geometry(f"{self.root.winfo_screenwidth()}x{self.root.winfo_screenheight()}+0+0")
        
        self.output_folder = tk.StringVar()
        self.is_processing = False
        
        self.setup_styles()
        
        self.create_widgets()
        
        self.center_window()
    
    def setup_styles(self):
        """Configura los estilos de la aplicación."""
        style = ttk.Style()
        style.theme_use('clam')
        
        style.configure('Primary.TButton', 
                       background='#4CAF50',
                       foreground='white',
                       font=('Arial', 10, 'bold'),
                       padding=10)
        
        style.configure('Secondary.TButton',
                       background='#2196F3',
                       foreground='white',
                       font=('Arial', 9),
                       padding=8)
    
    def center_window(self):
        """Centra la ventana en la pantalla."""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def create_widgets(self):
        """Crea todos los widgets de la interfaz."""
        
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        title_label = ttk.Label(
            main_frame,
            text="Generador de Dataset de Footystats",
            font=('Arial', 16, 'bold')
        )
        title_label.pack(pady=(0, 20))
        
        dates_frame = ttk.LabelFrame(main_frame, text="Rango de Fechas y Horas", padding="15")
        dates_frame.pack(fill=tk.X, pady=(0, 15))
        
        start_frame = ttk.Frame(dates_frame)
        start_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(start_frame, text="Fecha y Hora de Inicio:", font=('Arial', 10)).pack(anchor=tk.W)
        
        start_datetime_frame = ttk.Frame(start_frame)
        start_datetime_frame.pack(fill=tk.X, pady=(5, 0))
        
        self.start_date = DateEntry(
            start_datetime_frame,
            width=20,
            background='#2196F3',
            foreground='white',
            borderwidth=2,
            date_pattern='dd/mm/yyyy',
            font=('Arial', 11),
            showweeknumbers=False,
            selectmode='day',
            cursor='hand2',
            headersbackground='#1976D2',
            headersforeground='white',
            normalbackground='white',
            normalforeground='black',
            selectbackground='#4CAF50',
            selectforeground='white',
            weekendbackground='#f0f0f0',
            weekendforeground='#666666',
            othermonthforeground='#999999',
            othermonthbackground='white',
            disabledselectbackground='#cccccc',
            disabledselectforeground='#666666',
            year=datetime.now().year,
            month=datetime.now().month,
            day=datetime.now().day
        )
        self.start_date.pack(side=tk.LEFT, padx=(0, 15))
        self.start_date.bind("<<DateEntrySelected>>", self.validate_date_range)
        self.start_date._top_cal.bind('<Motion>', lambda e: self.start_date._top_cal.configure(cursor='hand2'))
        
        hour_frame_start = ttk.Frame(start_datetime_frame)
        hour_frame_start.pack(side=tk.LEFT)
        
        ttk.Label(hour_frame_start, text="Hora:").pack(side=tk.LEFT, padx=(0, 5))
        self.start_hour = ttk.Spinbox(hour_frame_start, from_=0, to=23, width=4, format="%02.0f")
        self.start_hour.set("00")
        self.start_hour.pack(side=tk.LEFT, padx=(0, 5))
        
        ttk.Label(hour_frame_start, text="Min:").pack(side=tk.LEFT, padx=(0, 5))
        self.start_minute = ttk.Spinbox(hour_frame_start, from_=0, to=59, width=4, format="%02.0f")
        self.start_minute.set("00")
        self.start_minute.pack(side=tk.LEFT)
        
        end_frame = ttk.Frame(dates_frame)
        end_frame.pack(fill=tk.X)
        
        ttk.Label(end_frame, text="Fecha y Hora de Fin:", font=('Arial', 10)).pack(anchor=tk.W)
        
        end_datetime_frame = ttk.Frame(end_frame)
        end_datetime_frame.pack(fill=tk.X, pady=(5, 0))
        
        self.end_date = DateEntry(
            end_datetime_frame,
            width=20,
            background='#2196F3',
            foreground='white',
            borderwidth=2,
            date_pattern='dd/mm/yyyy',
            font=('Arial', 11),
            showweeknumbers=False,
            selectmode='day',
            cursor='hand2',
            headersbackground='#1976D2',
            headersforeground='white',
            normalbackground='white',
            normalforeground='black',
            selectbackground='#4CAF50',
            selectforeground='white',
            weekendbackground='#f0f0f0',
            weekendforeground='#666666',
            othermonthforeground='#999999',
            othermonthbackground='white',
            disabledselectbackground='#cccccc',
            disabledselectforeground='#666666',
            year=datetime.now().year,
            month=datetime.now().month,
            day=datetime.now().day
        )
        self.end_date.pack(side=tk.LEFT, padx=(0, 15))
        self.end_date.bind("<<DateEntrySelected>>", self.validate_date_range)
        self.end_date._top_cal.bind('<Motion>', lambda e: self.end_date._top_cal.configure(cursor='hand2'))
        
        hour_frame_end = ttk.Frame(end_datetime_frame)
        hour_frame_end.pack(side=tk.LEFT)
        
        ttk.Label(hour_frame_end, text="Hora:").pack(side=tk.LEFT, padx=(0, 5))
        self.end_hour = ttk.Spinbox(hour_frame_end, from_=0, to=23, width=4, format="%02.0f")
        self.end_hour.set("23")
        self.end_hour.pack(side=tk.LEFT, padx=(0, 5))
        
        ttk.Label(hour_frame_end, text="Min:").pack(side=tk.LEFT, padx=(0, 5))
        self.end_minute = ttk.Spinbox(hour_frame_end, from_=0, to=59, width=4, format="%02.0f")
        self.end_minute.set("59")
        self.end_minute.pack(side=tk.LEFT)
        
        folder_frame = ttk.LabelFrame(main_frame, text="Carpeta de Salida", padding="15")
        folder_frame.pack(fill=tk.X, pady=(0, 15))
        
        folder_select_frame = ttk.Frame(folder_frame)
        folder_select_frame.pack(fill=tk.X)
        
        ttk.Entry(
            folder_select_frame,
            textvariable=self.output_folder,
            state='readonly',
            width=40
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        ttk.Button(
            folder_select_frame,
            text="Seleccionar Carpeta",
            command=self.select_output_folder,
            style='Secondary.TButton',
            cursor='hand2'
        ).pack(side=tk.LEFT)
        
        self.progress_frame = ttk.Frame(main_frame)
        self.progress_frame.pack(fill=tk.X, pady=(0, 15))
        
        self.progress_bar = ttk.Progressbar(
            self.progress_frame,
            mode='indeterminate',
            length=300
        )
        
        self.status_label = ttk.Label(
            self.progress_frame,
            text="",
            font=('Arial', 9, 'italic')
        )
        
        self.generate_button = ttk.Button(
            main_frame,
            text="Generar Dataset",
            command=self.start_generation,
            style='Primary.TButton',
            cursor='hand2'
        )
        self.generate_button.pack(pady=(10, 0))
        
        # Botón para abrir verificación de partidos
        self.verify_button = ttk.Button(
            main_frame,
            text="Verificar Partidos",
            command=self.open_verification_window,
            style='Secondary.TButton',
            cursor='hand2'
        )
        self.verify_button.pack(pady=(10, 0))
        
        self.graphics_button = ttk.Button(
            main_frame,
            text="Generar Gráficas",
            command=self.open_graphics_wizard,
            style='Secondary.TButton',
            cursor='hand2'
        )
        self.graphics_button.pack(pady=(10, 0))
        
    def select_output_folder(self):
        """Abre diálogo para seleccionar carpeta de salida."""
        folder = filedialog.askdirectory(
            title="Seleccione la carpeta donde guardar los datasets",
            initialdir="~"
        )
        if folder:
            self.output_folder.set(folder)
    
    def validate_date_range(self, event=None):
        """Valida que la fecha de fin no sea menor que la fecha de inicio."""
        try:
            start_dt = self.get_start_datetime()
            end_dt = self.get_end_datetime()
            
            if end_dt < start_dt:
                messagebox.showwarning(
                    "Rango de fechas inválido",
                    "La fecha de fin no puede ser anterior a la fecha de inicio.\n\nPor favor, ajuste las fechas."
                )
                self.end_date.set_date(start_dt.date())
                
        except Exception:
            pass
    
    def validate_inputs(self):
        """Valida que todos los campos estén completos."""
        if not self.output_folder.get():
            messagebox.showerror("Error", "Debe seleccionar una carpeta de salida")
            return False
        
        try:
            start_datetime = self.get_start_datetime()
            end_datetime = self.get_end_datetime()
            
            if start_datetime >= end_datetime:
                messagebox.showerror("Error", "La fecha de inicio debe ser anterior a la fecha de fin")
                return False
            
        except Exception as e:
            messagebox.showerror("Error", f"Error en las fechas: {str(e)}")
            return False
        
        return True
    
    def get_start_datetime(self):
        """Obtiene el datetime de inicio."""
        date = self.start_date.get_date()
        hour = int(self.start_hour.get())
        minute = int(self.start_minute.get())
        return datetime.combine(date, datetime.min.time()).replace(hour=hour, minute=minute)
    
    def get_end_datetime(self):
        """Obtiene el datetime de fin."""
        date = self.end_date.get_date()
        hour = int(self.end_hour.get())
        minute = int(self.end_minute.get())
        return datetime.combine(date, datetime.min.time()).replace(hour=hour, minute=minute)
    
    def start_generation(self):
        """Inicia el proceso de generación del dataset."""
        if not self.validate_inputs():
            return
        
        if self.is_processing:
            messagebox.showwarning("Advertencia", "Ya hay un proceso en ejecución")
            return
        
        self.is_processing = True
        self.generate_button.config(state='disabled')
        
        self.progress_bar.pack(fill=tk.X, pady=(0, 5))
        self.status_label.pack()
        self.progress_bar.start(10)
        self.status_label.config(text="Procesando...")
        
        import threading
        thread = threading.Thread(target=self.generate_dataset)
        thread.start()
    
    def generate_dataset(self):
        """Genera el dataset (se ejecuta en un hilo separado)."""
        try:
            start_dt = self.get_start_datetime()
            end_dt = self.get_end_datetime()
            
            self.update_status("Obteniendo partidos en rango de fechas...")
            
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            valid_matches = loop.run_until_complete(
                api_request.fetch_matches_by_date_range(
                    start_datetime=start_dt,
                    end_datetime=end_dt,
                    max_concurrent=8,  # Optimizado para Hobby plan (1800/hour)
                    status_callback=self.update_status
                )
            )
            
            self.update_status("Enriqueciendo con cuotas de Rushbet...")
            enricher = RushbetEnricher()
            valid_matches = loop.run_until_complete(
                enricher.enrich_matches_async(valid_matches)
            )
            loop.close()
            
            self.update_status("Configurando builder...")
            
            builder = DatasetBuilder()
            builder.set_dataset_folder(self.output_folder.get())
            
            if not valid_matches:
                raise ValueError("No se encontraron partidos en el rango de fechas especificado")
            
            self.update_status("Generando archivos...")
            
            USER_DATE = start_dt.date()
            
            self.update_status("Generando archivo de trends...")
            trends_path = builder.save_trends_txt(valid_matches, USER_DATE, start_date=start_dt.date(), end_date=end_dt.date())
            
            self.update_status("Generando archivos de GPT...")
            gpt_path = builder.save_gpt_output(valid_matches, USER_DATE, start_date=start_dt.date(), end_date=end_dt.date())
            
            self.update_status("Generando archivos de fixture analysis...")
            fixture_path = builder.save_fixture_analysis(valid_matches, USER_DATE, start_date=start_dt.date(), end_date=end_dt.date())
            
            odds_potential_mapping = {
                'odds_ft_over05': 'o05_potential',
                'odds_ft_under05': 'u05_potential',
                'odds_ft_over15': 'o15_potential',
                'odds_ft_under15': 'u15_potential',
                'odds_ft_over25': 'o25_potential',
                'odds_ft_under25': 'u25_potential',
                'odds_ft_over35': 'o35_potential',
                'odds_ft_under35': 'u35_potential',
                'odds_ft_over45': 'o45_potential',
                'odds_ft_under45': 'u45_potential',
                'odds_1st_half_over05': 'o05HT_potential',
                'odds_1st_half_over15': 'o15HT_potential',
                'odds_2nd_half_over05': 'o05_2H_potential',
                'odds_2nd_half_over15': 'o15_2H_potential',
                'odds_corners_over_85': 'corners_o85_potential',
                'odds_corners_over_95': 'corners_o95_potential',
                'odds_corners_over_105': 'corners_o105_potential',
                'odds_btts_yes': 'btts_potential',
                'odds_btts_1st_half_yes': 'btts_fhg_potential',
                'odds_btts_2nd_half_yes': 'btts_2hg_potential'
            }
            
            dataset_columns = [
                'league_name', 'id', 'match_date', 'status', 'home_name', 'away_name', 'season',
                'home_ppg', 'away_ppg', 'pre_match_home_ppg', 'pre_match_away_ppg',
                'pre_match_teamA_overall_ppg', 'pre_match_teamB_overall_ppg',
                'odds_ft_1', 'odds_ft_x', 'odds_ft_2',
                'odds_ft_over05', 'odd_o05_potential', 'o05_potential', 'o05_RB', 'gap_o05',
                'odds_ft_under05', 'odd_u05_potential', 'u05_potential', 'u05_RB', 'gap_u05',
                'odds_ft_over15', 'odd_o15_potential', 'o15_potential', 'o15_RB', 'gap_o15',
                'odds_ft_under15', 'odd_u15_potential', 'u15_potential', 'u15_RB', 'gap_u15',
                'odds_ft_over25', 'odd_o25_potential', 'o25_potential', 'o25_RB', 'gap_o25',
                'odds_ft_under25', 'odd_u25_potential', 'u25_potential', 'u25_RB', 'gap_u25',
                'odds_ft_over35', 'odd_o35_potential', 'o35_potential', 'o35_RB', 'gap_o35',
                'odds_ft_under35', 'odd_u35_potential', 'u35_potential', 'u35_RB', 'gap_u35',
                'odds_ft_over45', 'odd_o45_potential', 'o45_potential', 'o45_RB', 'gap_o45',
                'odds_ft_under45', 'odd_u45_potential', 'u45_potential', 'u45_RB', 'gap_u45',
                'odds_btts_yes', 'odd_btts_potential', 'btts_potential', 'btts_yes_RB', 'gap_btts',
                'odds_btts_no', 'btts_no_RB',
                'odds_btts_1st_half_yes', 'odd_btts_fhg_potential', 'btts_fhg_potential', 'btts_fhg_RB', 'gap_btts_fhg',
                'odds_btts_2nd_half_yes', 'odd_btts_2hg_potential', 'btts_2hg_potential', 'btts_2hg_RB', 'gap_btts_2hg',
                'odds_team_a_cs_yes', 'odds_team_a_cs_no', 'odds_team_b_cs_yes', 'odds_team_b_cs_no',
                'odds_doublechance_1x', 'odds_doublechance_12', 'odds_doublechance_x2',
                'odds_1st_half_result_1', 'odds_1st_half_result_x', 'odds_1st_half_result_2',
                'odds_1st_half_over05', 'odd_o05HT_potential', 'o05HT_potential', 'o05HT_RB', 'u05HT_RB', 'gap_o05HT',
                'odds_1st_half_over15', 'odd_o15HT_potential', 'o15HT_potential', 'gap_o15HT',
                'odds_2nd_half_result_1', 'odds_2nd_half_result_x', 'odds_2nd_half_result_2',
                'odds_2nd_half_over05', 'odd_o05_2H_potential', 'o05_2H_potential', 'o05_2H_RB', 'u05_2H_RB', 'gap_o05_2H',
                'odds_2nd_half_over15', 'odd_o15_2H_potential', 'o15_2H_potential', 'gap_o15_2H',
                'odds_dnb_1', 'odds_dnb_2',
                'corners_potential',
                'odds_corners_over_85', 'odd_corners_o85_potential', 'corners_o85_potential', 'corners_o85_RB', 'corners_u85_RB', 'gap_corners_o85',
                'odds_corners_over_95', 'odd_corners_o95_potential', 'corners_o95_potential', 'corners_o95_RB', 'corners_u95_RB', 'gap_corners_o95',
                'odds_corners_over_105', 'odd_corners_o105_potential', 'corners_o105_potential', 'gap_corners_o105',
                'offsides_potential', 'cards_potential', 'xG'
            ]
            
            column_rename_mapping = {
                'avg_potential': 'xG'
            }
            
            csv_path = builder.create_custom_dataset(
                json_data=valid_matches,
                columns=dataset_columns,
                date=USER_DATE,
                add_league_name=True,
                convert_timestamp=True,
                calculate_odds_gap=True,
                odds_potential_mapping=odds_potential_mapping,
                column_rename_mapping=column_rename_mapping,
                start_date=start_dt.date(),
                end_date=end_dt.date()
            )
            
            self.show_success_dialog(csv_path, len(valid_matches), start_dt, end_dt)
            
        except Exception as e:
            self.show_error_dialog(str(e))
        
        finally:
            self.root.after(0, self.reset_ui)
    
    def update_status(self, message):
        """Actualiza el mensaje de estado."""
        self.root.after(0, lambda: self.status_label.config(text=message))
    
    def reset_ui(self):
        """Restaura la UI al estado inicial."""
        self.progress_bar.stop()
        self.progress_bar.pack_forget()
        self.status_label.pack_forget()
        self.generate_button.config(state='normal')
        self.is_processing = False
    
    def show_success_dialog(self, csv_path, total_matches, start_dt, end_dt):
        """Muestra diálogo de éxito."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Proceso Completado")
        dialog.geometry("600x400")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (dialog.winfo_width() // 2)
        y = (dialog.winfo_screenheight() // 2) - (dialog.winfo_height() // 2)
        dialog.geometry(f'+{x}+{y}')
        
        frame = ttk.Frame(dialog, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)
        
        success_label = ttk.Label(
            frame,
            text="✓",
            font=('Arial', 48, 'bold'),
            foreground='green'
        )
        success_label.pack(pady=(0, 10))
        
        message_label = ttk.Label(
            frame,
            text="Dataset generado exitosamente",
            font=('Arial', 14, 'bold')
        )
        message_label.pack(pady=(0, 10))
        
        range_label = ttk.Label(
            frame,
            text=f"Rango: {start_dt.strftime('%d/%m/%Y %H:%M')} - {end_dt.strftime('%d/%m/%Y %H:%M')}",
            font=('Arial', 9, 'italic')
        )
        range_label.pack(pady=(0, 10))
        
        details_label = ttk.Label(
            frame,
            text=f"Total de partidos: {total_matches}\n\nArchivos generados:\n• Dataset: {csv_path.name}\n• Trends: Carpeta 'Trends' con archivos por liga\n• Fixture Analysis: Carpeta 'fixture_analysis' con archivos por liga",
            font=('Arial', 10),
            justify=tk.CENTER
        )
        details_label.pack(pady=(0, 20))
        
        ttk.Button(
            frame,
            text="Entendido",
            command=dialog.destroy,
            style='Primary.TButton',
            cursor='hand2'
        ).pack()
    
    def show_error_dialog(self, error_message):
        """Muestra diálogo de error."""
        self.root.after(0, lambda: messagebox.showerror(
            "Error",
            f"Ocurrió un error durante el proceso:\n\n{error_message}"
        ))
    
    def open_verification_window(self):
        """Abre la ventana de verificación de partidos."""
        VerificationWindow(self.root)
    
    def open_graphics_wizard(self):
        """Abre el wizard de generación de gráficas."""
        try:
            run_wizard(parent=self.root)
        except Exception as e:
            messagebox.showerror(
                "Error",
                f"No se pudo abrir el generador de gráficas:\n\n{str(e)}"
            )


def run_app():
    """Función principal para ejecutar la aplicación."""
    import sys
    
    root = tk.Tk()
    root.option_add('*TearOff', False)
    
    def handle_exception(exc_type, exc_value, exc_traceback):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
            return
        print(f"\n{'='*60}")
        print(f"ERROR NO MANEJADO:")
        print(f"{'='*60}")
        import traceback
        traceback.print_exception(exc_type, exc_value, exc_traceback)
        print(f"{'='*60}\n")
        messagebox.showerror(
            "Error Fatal",
            f"Ocurrió un error inesperado:\n\n{exc_type.__name__}: {exc_value}"
        )
    
    sys.excepthook = handle_exception
    root.report_callback_exception = lambda *args: handle_exception(*args)
    
    app = FootystatsApp(root)
    root.mainloop()
