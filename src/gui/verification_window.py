"""
Ventana de verificación de partidos.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime
import threading
import asyncio
from pathlib import Path
from ..verification import MatchVerifier


class VerificationWindow:
    """Ventana para verificar partidos y auditar resultados."""
    
    def __init__(self, parent):
        """
        Inicializa la ventana de verificación.
        
        Args:
            parent: Ventana padre
        """
        self.window = tk.Toplevel(parent)
        self.window.title("Verificación de Partidos")
        self.window.resizable(True, True)
        self.window.transient(parent)
        
        try:
            self.window.state('zoomed')
        except:
            try:
                self.window.attributes('-zoomed', True)
            except:
                self.window.geometry(f"{self.window.winfo_screenwidth()}x{self.window.winfo_screenheight()}+0+0")
        
        self.csv_file = tk.StringVar()
        self.output_folder = tk.StringVar()
        self.min_gap = tk.DoubleVar(value=10.0)
        self.verifier = None
        self.is_processing = False
        
        self.market_vars = {}
        
        self.setup_styles()
        self.create_widgets()
        self.center_window()
    
    def setup_styles(self):
        """Configura los estilos de la aplicación."""
        style = ttk.Style()
        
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
        self.window.update_idletasks()
        width = self.window.winfo_width()
        height = self.window.winfo_height()
        x = (self.window.winfo_screenwidth() // 2) - (width // 2)
        y = (self.window.winfo_screenheight() // 2) - (height // 2)
        self.window.geometry(f'{width}x{height}+{x}+{y}')
    
    def create_widgets(self):
        canvas_container = tk.Canvas(self.window)
        scrollbar = ttk.Scrollbar(self.window, orient="vertical", command=canvas_container.yview)
        main_frame = ttk.Frame(canvas_container, padding="20")
        
        def on_frame_configure(event):
            canvas_container.configure(scrollregion=canvas_container.bbox("all"))
            canvas_width = canvas_container.winfo_width()
            frame_width = event.width
            x_position = max((canvas_width - frame_width) // 2, 0)
            canvas_container.coords(frame_window, x_position, 0)
        
        main_frame.bind("<Configure>", on_frame_configure)
        
        frame_window = canvas_container.create_window((0, 0), window=main_frame, anchor="nw")
        canvas_container.configure(yscrollcommand=scrollbar.set)
        
        canvas_container.bind("<Configure>", lambda e: on_frame_configure(
            type('Event', (), {'width': main_frame.winfo_width()})()
        ))
        
        canvas_container.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        title_label = ttk.Label(
            main_frame,
            text="Verificador de Partidos",
            font=('Arial', 16, 'bold')
        )
        title_label.pack(pady=(0, 20))
        
        csv_frame = ttk.LabelFrame(main_frame, text="Archivo del Dataset", padding="15")
        csv_frame.pack(fill=tk.X, pady=(0, 15))
        
        csv_select_frame = ttk.Frame(csv_frame)
        csv_select_frame.pack(fill=tk.X)
        
        ttk.Entry(
            csv_select_frame,
            textvariable=self.csv_file,
            state='readonly',
            width=40
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        ttk.Button(
            csv_select_frame,
            text="Seleccionar Archivo",
            command=self.select_csv_file,
            style='Secondary.TButton',
            cursor='hand2'
        ).pack(side=tk.LEFT)
        
        ttk.Button(
            main_frame,
            text="Cargar Mercados desde Archivo",
            command=self.load_markets,
            style='Secondary.TButton',
            cursor='hand2'
        ).pack(pady=(0, 15))
        
        gap_frame = ttk.LabelFrame(main_frame, text="Gap Mínimo", padding="15")
        gap_frame.pack(fill=tk.X, pady=(0, 15))
        
        gap_input_frame = ttk.Frame(gap_frame)
        gap_input_frame.pack(fill=tk.X)
        
        ttk.Label(
            gap_input_frame,
            text="Valor mínimo del gap:",
            font=('Arial', 10)
        ).pack(side=tk.LEFT, padx=(0, 10))
        
        self.gap_spinbox = ttk.Spinbox(
            gap_input_frame,
            from_=0.0,
            to=100.0,
            increment=0.1,
            textvariable=self.min_gap,
            width=10
        )
        self.gap_spinbox.pack(side=tk.LEFT)
        
        markets_frame = ttk.LabelFrame(main_frame, text="Mercados Disponibles", padding="15")
        markets_frame.pack(fill=tk.X, pady=(0, 15))
        
        self.markets_container = ttk.Frame(markets_frame)
        self.markets_container.pack(fill=tk.X, expand=True)
        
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
        
        self.verify_button = ttk.Button(
            main_frame,
            text="Iniciar Verificación",
            command=self.start_verification,
            style='Primary.TButton',
            cursor='hand2'
        )
        self.verify_button.pack(pady=(10, 0))
    
    def select_csv_file(self):
        """Abre diálogo para seleccionar archivo XLSX."""
        filename = filedialog.askopenfilename(
            title="Seleccione el archivo del dataset",
            filetypes=[("Excel files", "*.xlsx"), ("All files", "*.*")],
            initialdir="~"
        )
        if filename:
            self.csv_file.set(filename)
    
    def select_output_folder(self):
        """Abre diálogo para seleccionar carpeta de salida."""
        folder = filedialog.askdirectory(
            title="Seleccione la carpeta donde guardar los resultados",
            initialdir="~"
        )
        if folder:
            self.output_folder.set(folder)
    
    def load_markets(self):
        """Carga los mercados disponibles desde el archivo."""
        if not self.csv_file.get():
            messagebox.showerror("Error", "Debe seleccionar un archivo primero")
            return
        
        try:
            self.verifier = MatchVerifier(self.csv_file.get())
            
            if not self.verifier.load_dataset():
                messagebox.showerror("Error", "No se pudo cargar el dataset")
                return
            
            available_markets = self.verifier.get_available_markets()
            
            if not available_markets:
                messagebox.showwarning("Advertencia", "No se encontraron mercados con GAP en el dataset")
                return
            
            for widget in self.markets_container.winfo_children():
                widget.destroy()
            
            self.market_vars.clear()
            
            default_checked = {
                "o25", "u25", "o15", "u35", "btts",
                "o05HT", "o05_2H", "corners_o85", "corners_o95",
            }

            for i, market in enumerate(available_markets):
                var = tk.BooleanVar(value=market in default_checked)
                self.market_vars[market] = var
                
                checkbox = ttk.Checkbutton(
                    self.markets_container,
                    text=market,
                    variable=var,
                    cursor='hand2'
                )
                checkbox.grid(row=i // 4, column=i % 4, sticky=tk.EW, padx=5, pady=2)
            
            for col in range(4):
                self.markets_container.columnconfigure(col, weight=1)
            
            messagebox.showinfo(
                "Mercados Cargados",
                f"Se encontraron {len(available_markets)} mercados disponibles"
            )
            
        except Exception as e:
            messagebox.showerror("Error", f"Error al cargar mercados: {str(e)}")
    
    def validate_inputs(self):
        """Valida que todos los campos estén completos."""
        if not self.csv_file.get():
            messagebox.showerror("Error", "Debe seleccionar un archivo")
            return False
        
        if not self.output_folder.get():
            messagebox.showerror("Error", "Debe seleccionar una carpeta de salida")
            return False
        
        if self.min_gap.get() <= 0:
            messagebox.showerror("Error", "El gap mínimo debe ser mayor a 0")
            return False
        
        selected_markets = [market for market, var in self.market_vars.items() if var.get()]
        if not selected_markets:
            messagebox.showerror("Error", "Debe seleccionar al menos un mercado")
            return False
        
        return True
    
    def start_verification(self):
        """Inicia el proceso de verificación."""
        if not self.validate_inputs():
            return
        
        if self.is_processing:
            messagebox.showwarning("Advertencia", "Ya hay un proceso en ejecución")
            return
        
        self.is_processing = True
        self.verify_button.config(state='disabled')
        
        self.progress_bar.pack(fill=tk.X, pady=(0, 5))
        self.status_label.pack()
        self.progress_bar.start(10)
        self.status_label.config(text="Iniciando verificación...")
        
        thread = threading.Thread(target=self.run_verification)
        thread.start()
    
    def run_verification(self):
        """Ejecuta el proceso de verificación (se ejecuta en un hilo separado)."""
        try:
            selected_markets = [market for market, var in self.market_vars.items() if var.get()]
            
            if not self.verifier:
                self.verifier = MatchVerifier(self.csv_file.get())
                self.verifier.load_dataset()
            
            self.verifier.set_output_folder(self.output_folder.get())
            
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            output_path = loop.run_until_complete(
                self.verifier.run_verification(
                    markets=selected_markets,
                    min_gap=self.min_gap.get(),
                    status_callback=self.update_status
                )
            )
            
            loop.close()
            
            self.show_success_dialog(output_path, selected_markets)
            
        except Exception as e:
            self.show_error_dialog(str(e))
        
        finally:
            self.window.after(0, self.reset_ui)
    
    def update_status(self, message):
        """Actualiza el mensaje de estado."""
        self.window.after(0, lambda: self.status_label.config(text=message))
    
    def reset_ui(self):
        """Restaura la UI al estado inicial."""
        self.progress_bar.stop()
        self.progress_bar.pack_forget()
        self.status_label.pack_forget()
        self.verify_button.config(state='normal')
        self.is_processing = False
    
    def show_success_dialog(self, output_path: Path, selected_markets: list):
        """Muestra diálogo de éxito."""
        messagebox.showinfo(
            "Verificación Completada",
            f"El archivo de verificación ha sido generado exitosamente:\n\n"
            f"Archivo: {output_path.name}\n"
            f"Mercados verificados: {len(selected_markets)}\n\n"
            f"Ubicación: {output_path}"
        )
    
    def show_error_dialog(self, error_message):
        """Muestra diálogo de error."""
        self.window.after(0, lambda: messagebox.showerror(
            "Error",
            f"Ocurrió un error durante la verificación:\n\n{error_message}"
        ))
