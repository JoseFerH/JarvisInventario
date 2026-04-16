"""
RPA Automation Script to Synchronize Inventory to ISC Legacy System.

Expected Screenshots needed in 'assets/' folder:
- username_label.png     : Label for the username field on login screen.
- menu_reportes.png      : Menu option for "Listados y Reportes".
- submenu_existencias.png: Submenu option for "Existencias".
- label_bodega.png       : Label for the "Bodega" input field.
- label_codigo.png       : Label for the "Código" input field in report.
- btn_buscar.png         : Button to generate/search the report.
- field_stock.png        : Field containing the system stock value.
- btn_cerrar_reporte.png : Button to close the report.
- menu_operaciones.png   : Menu option for "Operaciones".
- submenu_ajustes.png    : Submenu option for "Operación de Documentos Inventario".
- dropdown_tipo_doc.png  : Dropdown field for Document Type (AJE01/AJS01).
- input_codigo_ajuste.png: Label/Input field for product code in adjustments.
- input_cantidad_ajuste.png: Label/Input field for absolute quantity in adjustments.
- btn_guardar_ajuste.png : Button to insert/save the adjustment.
- dialog_imprimir.png    : The print confirmation dialog.

Optional:
- input_uom.png          : Label/Input field for Unit of Measure (if required).
"""
import time
import logging
import random
import os
import threading
import tkinter as tk
from tkinter import ttk, filedialog, scrolledtext, messagebox
import pandas as pd
import pyautogui
import pygetwindow as gw
import pyperclip
from typing import Tuple, Optional

# --- Configuration & Logging Setup ---
# Create a custom logging handler to update the GUI text widget
class GUIHandler(logging.Handler):
    def __init__(self, text_widget):
        super().__init__()
        self.text_widget = text_widget

    def emit(self, record):
        msg = self.format(record)
        def append():
            self.text_widget.insert(tk.END, msg + '\n')
            self.text_widget.see(tk.END)
        # Ensure thread-safe GUI updates
        self.text_widget.after(0, append)

logging.basicConfig(
    filename='log.txt',
    level=logging.INFO,
    format='%(asctime)s | %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

# Fail-safe enabled by default in PyAutoGUI: moving mouse to corner aborts script
pyautogui.FAILSAFE = True
# Global pause to ensure human-like delays after every PyAutoGUI action
pyautogui.PAUSE = 0.5


def human_type(text: str) -> None:
    """Emulate human typing with random small intervals to avoid freezing."""
    for char in text:
        pyautogui.write(char, interval=random.uniform(0.05, 0.15))

def click_template(image_path: str, confidence: float = 0.8, offset_x: int = 0, offset_y: int = 0) -> bool:
    """Finds an image on screen and clicks relative to its center."""
    try:
        location = pyautogui.locateOnScreen(image_path, confidence=confidence)
        if location:
            center = pyautogui.center(location)
            pyautogui.click(center.x + offset_x, center.y + offset_y)
            return True
        return False
    except pyautogui.ImageNotFoundException:
        logging.error(f"Template not found: {image_path}")
        return False
    except Exception as e:
        logging.error(f"Error locating {image_path}: {e}")
        return False

# --- Core Functions ---

def load_inventory(filepath: str) -> pd.DataFrame:
    """Read the Excel file and validate data types."""
    try:
        df = pd.read_excel(filepath)
        # Ensure required columns exist
        required_cols = ['CODIGO', 'CANTIDAD', 'FECHA']
        for col in required_cols:
            if col not in df.columns:
                raise ValueError(f"Missing required column: {col}")

        # Validate types
        df['CODIGO'] = df['CODIGO'].astype(str)
        df['CANTIDAD'] = pd.to_numeric(df['CANTIDAD'], errors='coerce')
        df['FECHA'] = pd.to_datetime(df['FECHA'], errors='coerce')

        # Drop invalid rows
        df = df.dropna(subset=['CANTIDAD', 'CODIGO'])

        logging.info(f"Loaded {len(df)} records from {filepath}")
        return df
    except Exception as e:
        logging.error(f"Failed to load inventory: {e}")
        raise

def system_login(user: str, pwd: str) -> bool:
    """Handle the initial authentication flow into ISC."""
    logging.info("Starting login sequence...")
    try:
        # Focus ISC Window
        windows = gw.getWindowsWithTitle("ISC")
        if windows:
            win = windows[0]
            if not win.isActive:
                try:
                    win.activate()
                except Exception:
                    win.minimize()
                    win.restore()
        else:
            logging.error("ISC Window not found.")
            return False

        time.sleep(1) # Wait for window to focus

        # Example flow: click username input, type, tab, type pwd, enter
        # In a real scenario, use template matching to find inputs.
        if click_template("assets/username_label.png", offset_x=100):
            human_type(user)
            pyautogui.press('tab')
            human_type(pwd)
            pyautogui.press('enter')
            time.sleep(3) # Wait for login
            logging.info("Login sequence completed.")
            return True
        else:
            logging.error("Login fields not found.")
            return False
    except Exception as e:
        logging.error(f"Login failed: {e}")
        return False

def get_system_stock(product_code: str) -> Optional[float]:
    """Navigate to stock report, filter by 'B001' and product, extract stock."""
    logging.info(f"Extracting system stock for {product_code}...")
    try:
        # Navigate menu
        if not click_template("assets/menu_reportes.png"): return None
        if not click_template("assets/submenu_existencias.png"): return None

        time.sleep(1)

        # Filter Warehouse B001
        if click_template("assets/label_bodega.png", offset_x=80):
            human_type("B001")
        else:
            return None

        # Filter Product Code
        if click_template("assets/label_codigo.png", offset_x=80):
            human_type(product_code)
        else:
            return None

        # Click search/generate
        if not click_template("assets/btn_buscar.png"): return None
        time.sleep(2) # wait for report

        # Extract stock logic
        # Option 1: OCR (Requires pytesseract + PIL, outside current reqs, sticking to clipboard/double click)
        # Option 2: Double click field and copy
        if click_template("assets/field_stock.png"):
            pyautogui.doubleClick()
            pyautogui.hotkey('ctrl', 'c')
            time.sleep(0.5)
            stock_str = pyperclip.paste()
            try:
                stock_val = float(stock_str)
                logging.info(f"Extracted stock {stock_val} for {product_code}")
                # Close report
                click_template("assets/btn_cerrar_reporte.png")
                return stock_val
            except ValueError:
                logging.error(f"Invalid stock value copied: '{stock_str}'")

        # Close report if failed extraction
        click_template("assets/btn_cerrar_reporte.png")
        return None

    except Exception as e:
        logging.error(f"Failed to get system stock for {product_code}: {e}")
        return None

def process_adjustment(code: str, quantity: float, doc_type: str) -> bool:
    """Navigate to adjustments, input details, and commit."""
    logging.info(f"Processing adjustment {doc_type} for {code}, qty {quantity}")
    try:
        if not click_template("assets/menu_operaciones.png"): return False
        if not click_template("assets/submenu_ajustes.png"): return False
        time.sleep(1)

        # Select Document Type
        if click_template("assets/dropdown_tipo_doc.png"):
            human_type(doc_type)
            pyautogui.press('enter')

        # Fill details
        if click_template("assets/input_codigo_ajuste.png", offset_x=80):
            human_type(code)

        if click_template("assets/input_cantidad_ajuste.png", offset_x=80):
            human_type(str(abs(quantity)))

        # Optional Unit of Measure handling
        # If UOM is required, the user must provide a default or look it up.
        # click_template("assets/input_uom.png", offset_x=80)
        # human_type("UN") # default units

        # Commit Action
        if click_template("assets/btn_guardar_ajuste.png"):
            time.sleep(1)
            # Acknowledge 'Print' dialog if appears
            if click_template("assets/dialog_imprimir.png"):
                pyautogui.press('enter') # Or click "No"

            logging.info("Adjustment committed.")
            return True
        return False

    except Exception as e:
        logging.error(f"Failed processing adjustment for {code}: {e}")
        return False

def verify_update(product_code: str, target_qty: float) -> bool:
    """Re-run report to verify system stock matches Excel."""
    logging.info(f"Verifying update for {product_code}...")
    new_stock = get_system_stock(product_code)
    if new_stock is not None and abs(new_stock - target_qty) < 0.01: # handle float precision
        logging.info(f"Verification successful. Stock is now {new_stock}")
        return True
    else:
        logging.warning(f"Verification failed. Expected {target_qty}, got {new_stock}")
        return False

def run_automation(df: pd.DataFrame, target_date: str, completion_callback) -> None:
    """Runs the entire RPA process for a specific date. Intended to be run in a separate thread."""
    try:
        # Filter DataFrame by the selected date
        # Assuming the date is a string representation or timestamp, we convert both to string for comparison
        df_filtered = df[df['FECHA'].dt.strftime('%Y-%m-%d') == target_date]

        if df_filtered.empty:
            logging.warning(f"No hay registros para la fecha {target_date}.")
            return

        logging.info(f"Iniciando proceso para {len(df_filtered)} registros en la fecha {target_date}.")

        # 1. Login
        # Load credentials safely from environment variables
        user = os.environ.get("ISC_USER", "admin")
        pwd = os.environ.get("ISC_PASSWORD", "password")
        if not system_login(user, pwd):
            logging.error("Login failed. Check credentials or ensure ISC is open.")
            # return # Commented out for demonstration if ISC is not open

        # 2. Process Items
        for index, row in df_filtered.iterrows():
            code = row['CODIGO']
            excel_qty = row['CANTIDAD']

            logging.info(f"--- Processing Product: {code} ---")

            sys_qty = get_system_stock(code)

            if sys_qty is None:
                logging.error(f"{code} | Fail | N/A | {excel_qty} | Could not extract system quantity")
                continue

            delta = excel_qty - sys_qty

            if delta == 0:
                logging.info(f"{code} | Success | {sys_qty} | {excel_qty} | No adjustment needed")
                continue

            doc_type = "AJE01" if delta > 0 else "AJS01"
            adj_amount = abs(delta)

            if process_adjustment(code, adj_amount, doc_type):
                if verify_update(code, excel_qty):
                     logging.info(f"{code} | Success | {sys_qty} | {excel_qty} | Adjusted {delta} ({doc_type})")
                else:
                     logging.warning(f"{code} | Fail | {sys_qty} | {excel_qty} | Adjustment {delta} completed but verify failed")
            else:
                 logging.error(f"{code} | Fail | {sys_qty} | {excel_qty} | Failed to process adjustment {delta} ({doc_type})")

        logging.info("--- Proceso Finalizado ---")
    except Exception as e:
        logging.error(f"Error inesperado durante la ejecución: {e}")
    finally:
        completion_callback()


class InventoryApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Sincronización de Inventario ISC")
        self.geometry("600x500")
        self.configure(padx=20, pady=20)

        self.df = None # Store the loaded dataframe

        # UI Elements
        self.frame_top = tk.Frame(self)
        self.frame_top.pack(fill=tk.X, pady=(0, 10))

        self.btn_load = tk.Button(
            self.frame_top,
            text="Cargar Excel",
            command=self.load_excel,
            font=("Helvetica", 12, "bold"),
            bg="#2196F3",
            fg="white",
            padx=10,
            pady=5
        )
        self.btn_load.pack(side=tk.LEFT, padx=(0, 10))

        self.lbl_status = tk.Label(self.frame_top, text="Esperando archivo...", font=("Helvetica", 10))
        self.lbl_status.pack(side=tk.LEFT)

        self.frame_date = tk.Frame(self)
        self.frame_date.pack(fill=tk.X, pady=(0, 10))

        tk.Label(self.frame_date, text="Seleccione Fecha:", font=("Helvetica", 10)).pack(side=tk.LEFT, padx=(0, 10))
        self.combo_date = ttk.Combobox(self.frame_date, state="readonly", width=15)
        self.combo_date.pack(side=tk.LEFT, padx=(0, 10))

        self.btn_start = tk.Button(
            self.frame_date,
            text="Iniciar Proceso",
            command=self.start_process,
            font=("Helvetica", 12, "bold"),
            bg="#4CAF50",
            fg="white",
            padx=10,
            pady=5,
            state=tk.DISABLED
        )
        self.btn_start.pack(side=tk.LEFT)

        self.text_log = scrolledtext.ScrolledText(self, width=70, height=15, font=("Consolas", 9))
        self.text_log.pack(fill=tk.BOTH, expand=True)

        # Setup GUI Logger
        gui_handler = GUIHandler(self.text_log)
        gui_handler.setFormatter(logging.Formatter('%(asctime)s | %(message)s', datefmt='%H:%M:%S'))
        logging.getLogger().addHandler(gui_handler)

        logging.info("Aplicación iniciada. Por favor cargue un archivo Excel.")

    def load_excel(self):
        file_path = filedialog.askopenfilename(
            title="Seleccionar archivo de Inventario",
            filetypes=[("Excel files", "*.xlsx *.xls")]
        )
        if not file_path:
            return

        try:
            self.df = load_inventory(file_path)
            # Extract unique dates formatted as strings
            dates = self.df['FECHA'].dt.strftime('%Y-%m-%d').dropna().unique().tolist()
            dates.sort()

            if not dates:
                messagebox.showerror("Error", "No se encontraron fechas válidas en el archivo.")
                return

            self.combo_date['values'] = dates
            self.combo_date.current(0) # Select first date

            self.lbl_status.config(text=f"Archivo cargado: {os.path.basename(file_path)}")
            self.btn_start.config(state=tk.NORMAL)
            logging.info(f"Archivo cargado correctamente. Fechas disponibles: {len(dates)}")
        except Exception as e:
            messagebox.showerror("Error", f"Error al cargar el archivo: {e}")
            logging.error(f"Error al cargar el archivo: {e}")

    def start_process(self):
        selected_date = self.combo_date.get()
        if not selected_date or self.df is None:
            return

        self.btn_load.config(state=tk.DISABLED)
        self.btn_start.config(state=tk.DISABLED, text="Ejecutando...")
        self.combo_date.config(state=tk.DISABLED)

        logging.info(f"Iniciando ejecución para la fecha: {selected_date}")

        # Run automation in a separate thread to keep UI responsive
        threading.Thread(
            target=run_automation,
            args=(self.df, selected_date, self.on_automation_complete),
            daemon=True
        ).start()

    def on_automation_complete(self):
        # Must be called safely on the main thread via 'after' if updating UI directly from another thread
        def reset_ui():
            self.btn_load.config(state=tk.NORMAL)
            self.btn_start.config(state=tk.NORMAL, text="Iniciar Proceso")
            self.combo_date.config(state="readonly")
            messagebox.showinfo("Completado", "El proceso de sincronización ha finalizado para la fecha seleccionada.")
        self.after(0, reset_ui)

def main():
    app = InventoryApp()
    app.mainloop()

if __name__ == "__main__":
    main()
