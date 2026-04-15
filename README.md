# Sincronización de Inventario ISC

Este proyecto es una herramienta de Automatización Robótica de Procesos (RPA) diseñada para sincronizar un inventario desde un archivo de Excel hacia el sistema legacy "ISC".

## Requisitos Previos

1. **Python 3.12+**: Asegúrate de tener Python instalado.
2. **Dependencias**: Instala las librerías necesarias ejecutando el siguiente comando en tu terminal:
   ```bash
   pip install -r requirements.txt
   ```
3. **Variables de Entorno (Opcional pero recomendado)**:
   Puedes configurar las variables `ISC_USER` y `ISC_PASSWORD` en tu entorno para que el bot inicie sesión automáticamente sin necesidad de modificar el código.

## Paso a Paso para la Ejecución

1. **Preparar el Archivo Excel**:
   Asegúrate de tener un archivo Excel (ej. `inventory.xlsx`) que contenga al menos las columnas: `CODIGO`, `CANTIDAD`, y `FECHA`.

2. **Preparar la Carpeta de Assets (Capturas de Pantalla)**:
   El bot utiliza reconocimiento de imágenes para saber dónde hacer clic. Debes crear una carpeta llamada `assets` en el mismo directorio donde se encuentra el script y guardar allí las siguientes capturas de pantalla en formato `.png` (recorta solo el elemento visual clave, como el texto de la etiqueta o el icono del botón):

   * `username_label.png`: Etiqueta del campo de usuario en la pantalla de inicio de sesión (ej. texto "Usuario:").
   * `menu_reportes.png`: Opción del menú principal "Listados y Reportes".
   * `submenu_existencias.png`: Opción del submenú "Existencias".
   * `label_bodega.png`: Etiqueta del campo de entrada "Bodega" (ej. texto "Bodega:").
   * `label_codigo.png`: Etiqueta del campo de entrada "Código" en el reporte.
   * `btn_buscar.png`: Botón para generar/buscar el reporte.
   * `field_stock.png`: El campo en blanco o la celda donde aparece el valor del stock en el sistema.
   * `btn_cerrar_reporte.png`: Botón para cerrar el reporte generado.
   * `menu_operaciones.png`: Opción del menú principal "Operaciones".
   * `submenu_ajustes.png`: Opción del submenú "Operación de Documentos Inventario".
   * `dropdown_tipo_doc.png`: Campo desplegable para seleccionar el Tipo de Documento (AJE01/AJS01).
   * `input_codigo_ajuste.png`: Etiqueta o campo de entrada para el código de producto en los ajustes.
   * `input_cantidad_ajuste.png`: Etiqueta o campo de entrada para la cantidad absoluta en los ajustes.
   * `btn_guardar_ajuste.png`: Botón para guardar o insertar el ajuste.
   * `dialog_imprimir.png`: El cuadro de diálogo de confirmación de impresión que aparece tras guardar.

   *Opcional:*
   * `input_uom.png`: Si se requiere Unidad de Medida, captura la etiqueta correspondiente.

3. **Ejecutar la Aplicación**:
   Ejecuta el script principal que abrirá la interfaz gráfica:
   ```bash
   python sync_inventory.py
   ```

4. **Uso de la Interfaz Gráfica**:
   * Al abrir la aplicación, haz clic en el botón **"Cargar Excel e Iniciar"**.
   * Se abrirá un explorador de archivos; selecciona tu archivo `.xlsx`.
   * El proceso comenzará automáticamente. **Por favor, no muevas el mouse ni uses el teclado** mientras el bot está trabajando en el sistema ISC.
   * Podrás ver el progreso en tiempo real en la caja de texto de la interfaz gráfica.

## Notas de Seguridad (Fail-Safe)

El script incluye un mecanismo de seguridad ("Fail-safe"). Si el bot comienza a comportarse de forma errática o necesitas detenerlo de inmediato, **mueve el cursor del mouse rápidamente hacia cualquiera de las cuatro esquinas de la pantalla**. Esto provocará un error intencional y detendrá la ejecución del bot.
