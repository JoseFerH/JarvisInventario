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
import pandas as pd
import pyautogui
import pygetwindow as gw
import pyperclip
from typing import Tuple, Optional

# --- Configuration & Logging Setup ---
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

def main():
    excel_path = "inventory.xlsx"

    # 1. Load Inventory
    if not os.path.exists(excel_path):
        logging.error(f"Excel file {excel_path} not found.")
        print(f"Please ensure {excel_path} exists.")
        return

    df = load_inventory(excel_path)

    # 2. Login
    # Load credentials safely from environment variables
    user = os.environ.get("ISC_USER", "admin")
    pwd = os.environ.get("ISC_PASSWORD", "password")
    if not system_login(user, pwd):
        print("Login failed. Check logs.")
        # return # Commented out for demonstration if ISC is not open

    # 3. Process Items
    for index, row in df.iterrows():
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

if __name__ == "__main__":
    main()
