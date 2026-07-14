# AI Agent for Automatic Earthquake Data Collection

Este proyecto automatiza la descarga de datos sísmicos desde el sitio web oficial del **National Center for Seismology de India**.

El programa utiliza Selenium para abrir Google Chrome, aplicar filtros por fecha, cambiar desde la vista de mapa a la vista de tabla, descargar los registros de cada año y consolidarlos en un único archivo CSV.

## Objetivo

Crear un agente automático capaz de:

- abrir el sitio web del National Center for Seismology;
- seleccionar un rango de fechas;
- descargar los datos disponibles;
- repetir el proceso para cada año configurado;
- unir todos los registros;
- eliminar duplicados;
- generar un archivo CSV final.

## Sitio web utilizado

```text
https://riseq.seismo.gov.in/riseq/earthquake/recent_earthquake
```

## Periodo configurado

El script está configurado actualmente para descargar:

- desde el 1 de enero de 2025 hasta el 31 de diciembre de 2025;
- desde el 1 de enero de 2026 hasta el 13 de julio de 2026.

Estas fechas pueden modificarse dentro del código.

## Resultado obtenido

En la ejecución de prueba se obtuvieron:

```text
2025: 1862 registros
2026: 1580 registros
Duplicados eliminados: 0
Registros finales: 3442
```

El archivo final generado es:

```text
Earthquake_Database.csv
```

## Columnas del CSV

El archivo final contiene las siguientes columnas:

- `Date`
- `Latitude`
- `Longitude`
- `Depth`
- `Magnitude`
- `Location`
- `Region`

La columna `Details` de la página web no se incluye.

## Tecnologías utilizadas

- Python
- Selenium
- Pandas
- OpenPyXL
- Google Chrome

## Requisitos

Antes de ejecutar el programa debes tener instalado:

- Python 3.10 o superior;
- Google Chrome;
- conexión a Internet.

## Instalación

Abre una terminal en la carpeta del proyecto e instala las dependencias:

```powershell
py -m pip install selenium pandas openpyxl
```

Para comprobar que las librerías quedaron instaladas:

```powershell
py -m pip show selenium pandas openpyxl
```

## Estructura del proyecto

```text
Sistemas Inteligentes/
├── descargar_sismos.py
├── README.md
└── Earthquake_Database.csv
```

Durante la ejecución también puede crearse temporalmente:

```text
descargas_temporales/
```

Esta carpeta contiene los archivos Excel descargados por año. El programa puede eliminarlos automáticamente después de generar el CSV final.

## Ejecución

Desde la terminal, ubícate en la carpeta donde está guardado el archivo:

```powershell
cd "C:\Users\golma\OneDrive\Escritorio\Sistemas Inteligentes"
```

Luego ejecuta:

```powershell
py descargar_sismos.py
```

No es necesario abrir Google Chrome manualmente. El programa abrirá una ventana nueva de Chrome y realizará todo el proceso automáticamente.

Mientras el programa se ejecuta:

- no cierres la ventana de Chrome;
- evita hacer clic dentro de la ventana automatizada;
- espera hasta que la terminal indique que el proceso terminó correctamente.

## Funcionamiento

El programa realiza los siguientes pasos:

1. Abre Google Chrome.
2. Ingresa al sitio del National Center for Seismology.
3. Escribe la fecha inicial y final.
4. Presiona el botón `Apply`.
5. Cambia desde la vista de mapa a la vista de tabla.
6. Presiona el botón de descarga.
7. Guarda un archivo Excel temporal por cada año.
8. Detecta automáticamente la fila real de encabezados en cada Excel.
9. Lee y limpia los datos.
10. Une los registros de todos los años.
11. Elimina registros duplicados.
12. Ordena los terremotos por fecha.
13. Genera `Earthquake_Database.csv`.

## Configuración de fechas

Dentro del archivo `descargar_sismos.py` se encuentran estas variables:

```python
ANIO_INICIAL = 2025
FECHA_CORTE = date(2026, 7, 13)
```

Para comenzar desde otro año, modifica:

```python
ANIO_INICIAL = 2020
```

Para cambiar la fecha final, modifica:

```python
FECHA_CORTE = date(2026, 12, 31)
```

## Archivos temporales

El código utiliza esta opción:

```python
CONSERVAR_EXCEL_TEMPORALES = False
```

Cuando está en `False`, los archivos Excel descargados se eliminan después de generar el CSV.

Para conservarlos, cambia la opción a:

```python
CONSERVAR_EXCEL_TEMPORALES = True
```

## Salida esperada en la terminal

Una ejecución correcta muestra mensajes similares a:

```text
Procesando 2025: 01-01-2025 a 31-12-2025
Descarga completada: earthquakes_2025.xlsx

Procesando 2026: 01-01-2026 a 13-07-2026
Descarga completada: earthquakes_2026.xlsx

2025: encabezado encontrado en la fila 2 del archivo.
2025: 1862 registros leídos.
2026: encabezado encontrado en la fila 2 del archivo.
2026: 1580 registros leídos.

Duplicados eliminados: 0

Proceso completado correctamente.
Registros finales: 3442
CSV generado en:
...\Earthquake_Database.csv
```

## Posibles errores

### El comando `pip` no se reconoce

Utiliza:

```powershell
py -m pip install selenium pandas openpyxl
```

en lugar de:

```powershell
pip install selenium pandas openpyxl
```

### Chrome no se abre

Comprueba que Google Chrome esté instalado y actualizado.

También puedes actualizar Selenium:

```powershell
py -m pip install --upgrade selenium
```

### La descarga demora demasiado

Verifica tu conexión a Internet y vuelve a ejecutar el programa.

La página puede tardar dependiendo de la cantidad de registros solicitados.

### La estructura de la página cambia

El programa utiliza los siguientes identificadores y selectores HTML:

```text
maptoggle
start_time
end_time
archive_eqs
input[name='submit'][value='Apply']
button.buttons-excel.buttons-html5
```

Si el sitio cambia su estructura, estos selectores deberán actualizarse.

### Se genera `error_selenium.png`

Cuando ocurre un error, el programa guarda automáticamente una captura de pantalla llamada:

```text
error_selenium.png
```

Esta imagen sirve para revisar en qué etapa se encontraba la página cuando ocurrió el problema.

## Notas

- El archivo CSV utiliza codificación `utf-8-sig`, compatible con Microsoft Excel.
- El agente no utiliza coordenadas del cursor; identifica directamente los elementos HTML de la página.
- Selenium administra automáticamente el controlador de Google Chrome mediante Selenium Manager.
- El proyecto descarga primero archivos Excel temporales porque esa es la opción de exportación disponible en la página, pero el resultado final solicitado es solamente un CSV.

## Uso responsable

El sitio web debe utilizarse de forma responsable. Se recomienda evitar ejecuciones excesivamente frecuentes para no generar solicitudes innecesarias al servidor.
