from __future__ import annotations

import shutil
import time
from datetime import date
from pathlib import Path

import pandas as pd
from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


# ============================================================
# CONFIGURACIÓN
# ============================================================

URL = "https://riseq.seismo.gov.in/riseq/earthquake/recent_earthquake"

# Cambia solamente esta línea si debes comenzar desde otro año.
ANIO_INICIAL = 2025

# El año 2026 se descargará únicamente hasta esta fecha.
FECHA_CORTE = date(2026, 7, 13)

ARCHIVO_SALIDA = Path("Earthquake_Database.csv")
CARPETA_TEMPORAL = Path("descargas_temporales")

# False: al terminar deja solamente el CSV.
# True: también conserva los Excel descargados por año.
CONSERVAR_EXCEL_TEMPORALES = False

TIEMPO_ESPERA_PAGINA = 45
TIEMPO_ESPERA_DESCARGA = 180


# Selectores obtenidos desde la página.
ID_BOTON_TABLA = "maptoggle"
ID_FECHA_INICIAL = "start_time"
ID_FECHA_FINAL = "end_time"
ID_TABLA = "archive_eqs"

SELECTOR_APPLY = "input[name='submit'][value='Apply']"
SELECTOR_DESCARGA_EXCEL = "button.buttons-excel.buttons-html5"


# Columnas que tendrá el CSV final.
COLUMNAS_FINALES = [
    "Date",
    "Latitude",
    "Longitude",
    "Depth",
    "Magnitude",
    "Location",
    "Region",
]


def crear_navegador() -> webdriver.Chrome:
    """
    Abre Google Chrome y configura la carpeta de descargas.

    Selenium Manager administra automáticamente ChromeDriver,
    por lo que normalmente no es necesario descargarlo manualmente.
    """
    CARPETA_TEMPORAL.mkdir(parents=True, exist_ok=True)

    opciones = webdriver.ChromeOptions()
    opciones.add_argument("--start-maximized")
    opciones.add_argument("--disable-notifications")

    preferencias = {
        "download.default_directory": str(CARPETA_TEMPORAL.resolve()),
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "profile.default_content_settings.popups": 0,
        "safebrowsing.enabled": True,
    }
    opciones.add_experimental_option("prefs", preferencias)

    return webdriver.Chrome(options=opciones)


def esperar_documento(driver: webdriver.Chrome, espera: WebDriverWait) -> None:
    """Espera hasta que el documento HTML termine de cargar."""
    espera.until(
        lambda navegador: navegador.execute_script(
            "return document.readyState"
        )
        == "complete"
    )


def escribir_fecha(
    driver: webdriver.Chrome,
    espera: WebDriverWait,
    element_id: str,
    valor: str,
) -> None:
    """
    Limpia un campo de fecha y escribe una fecha en formato dd-mm-yyyy.
    """
    campo = espera.until(
        EC.element_to_be_clickable((By.ID, element_id))
    )

    driver.execute_script(
        "arguments[0].scrollIntoView({block: 'center'});",
        campo,
    )

    campo.click()
    campo.send_keys(Keys.CONTROL, "a")
    campo.send_keys(Keys.BACKSPACE)
    campo.send_keys(valor)

    # Notifica a la página que el contenido del input cambió.
    driver.execute_script(
        """
        arguments[0].dispatchEvent(
            new Event('input', {bubbles: true})
        );
        arguments[0].dispatchEvent(
            new Event('change', {bubbles: true})
        );
        """,
        campo,
    )


def esperar_archivo_descargado(
    archivos_anteriores: set[Path],
    timeout: int = TIEMPO_ESPERA_DESCARGA,
) -> Path:
    """
    Espera a que Chrome termine una descarga y devuelve el archivo nuevo.
    """
    limite = time.time() + timeout

    while time.time() < limite:
        parciales = list(CARPETA_TEMPORAL.glob("*.crdownload"))

        archivos_actuales = {
            archivo
            for archivo in CARPETA_TEMPORAL.iterdir()
            if archivo.is_file()
        }

        candidatos = [
            archivo
            for archivo in archivos_actuales - archivos_anteriores
            if archivo.suffix.lower() in {".xlsx", ".xls", ".csv"}
            and archivo.stat().st_size > 0
        ]

        if candidatos and not parciales:
            archivo_nuevo = max(
                candidatos,
                key=lambda archivo: archivo.stat().st_mtime,
            )

            # Pequeña espera adicional para evitar leerlo mientras
            # Chrome todavía termina de liberarlo.
            time.sleep(1)
            return archivo_nuevo

        time.sleep(0.5)

    raise TimeoutError(
        "La descarga no terminó dentro del tiempo esperado."
    )


def descargar_anio(
    driver: webdriver.Chrome,
    anio: int,
    fecha_inicio: date,
    fecha_fin: date,
) -> Path:
    """
    Filtra un año en la página, abre la tabla y descarga su Excel.
    """
    espera = WebDriverWait(driver, TIEMPO_ESPERA_PAGINA)

    desde = fecha_inicio.strftime("%d-%m-%Y")
    hasta = fecha_fin.strftime("%d-%m-%Y")

    print(f"\nProcesando {anio}: {desde} a {hasta}")

    # Recarga la página para comenzar cada año desde la vista del mapa.
    driver.get(URL)
    esperar_documento(driver, espera)

    escribir_fecha(
        driver,
        espera,
        ID_FECHA_INICIAL,
        desde,
    )
    escribir_fecha(
        driver,
        espera,
        ID_FECHA_FINAL,
        hasta,
    )

    boton_apply = espera.until(
        EC.element_to_be_clickable(
            (By.CSS_SELECTOR, SELECTOR_APPLY)
        )
    )

    driver.execute_script(
        "arguments[0].scrollIntoView({block: 'center'});",
        boton_apply,
    )
    boton_apply.click()

    # Puede existir una recarga completa o una actualización dinámica.
    try:
        espera.until(EC.staleness_of(boton_apply))
    except TimeoutException:
        pass

    esperar_documento(driver, espera)

    # Confirma que la página conserva las fechas aplicadas.
    espera.until(
        lambda navegador: navegador.find_element(
            By.ID,
            ID_FECHA_INICIAL,
        ).get_attribute("value")
        == desde
    )
    espera.until(
        lambda navegador: navegador.find_element(
            By.ID,
            ID_FECHA_FINAL,
        ).get_attribute("value")
        == hasta
    )

    # Cambia del mapa a la vista de tabla.
    boton_tabla = espera.until(
        EC.element_to_be_clickable(
            (By.ID, ID_BOTON_TABLA)
        )
    )
    driver.execute_script(
        "arguments[0].click();",
        boton_tabla,
    )

    # Espera la tabla y el botón de exportación.
    espera.until(
        EC.presence_of_element_located((By.ID, ID_TABLA))
    )

    boton_descarga = espera.until(
        EC.element_to_be_clickable(
            (By.CSS_SELECTOR, SELECTOR_DESCARGA_EXCEL)
        )
    )

    archivos_anteriores = {
        archivo
        for archivo in CARPETA_TEMPORAL.iterdir()
        if archivo.is_file()
    }

    driver.execute_script(
        "arguments[0].scrollIntoView({block: 'center'});",
        boton_descarga,
    )
    driver.execute_script(
        "arguments[0].click();",
        boton_descarga,
    )

    archivo_descargado = esperar_archivo_descargado(
        archivos_anteriores
    )

    extension = archivo_descargado.suffix.lower()
    destino = CARPETA_TEMPORAL / f"earthquakes_{anio}{extension}"

    if destino.exists():
        destino.unlink()

    archivo_descargado.rename(destino)

    print(f"Descarga completada: {destino.name}")
    return destino


def limpiar_nombre_columna(columna: object) -> str:
    """Normaliza espacios y saltos de línea en un encabezado."""
    return " ".join(str(columna).split())


def leer_archivo_anual(
    ruta: Path,
    anio: int,
) -> pd.DataFrame:
    """
    Lee el archivo descargado, detecta automáticamente la fila
    que contiene los encabezados reales y deja las columnas finales.
    """

    columnas_requeridas = [
        "Origin Time",
        "Lat",
        "Long",
        "Depth",
        "Magnitude",
        "Region",
        "Location",
    ]

    # Primero leemos las primeras filas sin asumir dónde está
    # el encabezado verdadero.
    if ruta.suffix.lower() == ".csv":
        vista_previa = pd.read_csv(
            ruta,
            header=None,
            nrows=20,
        )
    else:
        vista_previa = pd.read_excel(
            ruta,
            header=None,
            nrows=20,
        )

    fila_encabezado = None

    # Busca la fila que contiene los nombres de columnas reales.
    for indice, fila in vista_previa.iterrows():
        valores = {
            limpiar_nombre_columna(valor)
            for valor in fila.dropna().tolist()
        }

        if set(columnas_requeridas).issubset(valores):
            fila_encabezado = indice
            break

    if fila_encabezado is None:
        raise ValueError(
            f"No se encontró la fila de encabezados en el archivo "
            f"correspondiente a {anio}."
        )

    print(
        f"{anio}: encabezado encontrado en la fila "
        f"{fila_encabezado + 1} del archivo."
    )

    # Vuelve a leer el archivo usando la fila correcta como encabezado.
    if ruta.suffix.lower() == ".csv":
        tabla = pd.read_csv(
            ruta,
            header=fila_encabezado,
        )
    else:
        tabla = pd.read_excel(
            ruta,
            header=fila_encabezado,
        )

    tabla.columns = [
        limpiar_nombre_columna(columna)
        for columna in tabla.columns
    ]

    # Elimina columnas completamente vacías.
    tabla = tabla.dropna(
        axis=1,
        how="all",
    )

    faltantes = [
        columna
        for columna in columnas_requeridas
        if columna not in tabla.columns
    ]

    if faltantes:
        raise ValueError(
            f"El archivo de {anio} no contiene estas columnas: "
            f"{faltantes}. Columnas encontradas: "
            f"{list(tabla.columns)}"
        )

    tabla = tabla[columnas_requeridas].copy()

    tabla = tabla.rename(
        columns={
            "Origin Time": "Date",
            "Lat": "Latitude",
            "Long": "Longitude",
        }
    )

    # Limpia saltos de línea y espacios sobrantes.
    for columna in ["Date", "Location", "Region"]:
        tabla[columna] = (
            tabla[columna]
            .astype(str)
            .str.replace(r"\s+", " ", regex=True)
            .str.strip()
        )

    # Elimina filas completamente vacías.
    tabla = tabla.dropna(
        how="all",
    )

    # Elimina posibles filas que repitan los encabezados.
    tabla = tabla[
        tabla["Date"].astype(str).str.strip() != "Origin Time"
    ]

    return tabla[COLUMNAS_FINALES]


def consolidar_archivos(
    archivos: list[tuple[int, Path]],
) -> pd.DataFrame:
    """
    Une todos los años, elimina duplicados y ordena por fecha.
    """
    tablas = []

    for anio, archivo in archivos:
        tabla_anual = leer_archivo_anual(archivo, anio)
        print(
            f"{anio}: {len(tabla_anual)} registros leídos."
        )
        tablas.append(tabla_anual)

    if not tablas:
        raise ValueError(
            "No se descargaron archivos para consolidar."
        )

    resultado = pd.concat(
        tablas,
        ignore_index=True,
    )

    antes = len(resultado)

    resultado = resultado.drop_duplicates(
        subset=COLUMNAS_FINALES,
        keep="first",
    ).copy()

    eliminados = antes - len(resultado)

    # Columna auxiliar únicamente para ordenar cronológicamente.
    fecha_limpia = (
        resultado["Date"]
        .astype(str)
        .str.replace(" IST", "", regex=False)
        .str.strip()
    )

    resultado["_fecha_orden"] = pd.to_datetime(
        fecha_limpia,
        format="%Y-%m-%d %H:%M:%S",
        errors="coerce",
    )

    resultado = (
        resultado.sort_values(
            by="_fecha_orden",
            ascending=True,
            na_position="last",
            kind="stable",
        )
        .drop(columns=["_fecha_orden"])
        .reset_index(drop=True)
    )

    print(f"\nDuplicados eliminados: {eliminados}")
    return resultado[COLUMNAS_FINALES]


def limpiar_temporales(
    archivos: list[tuple[int, Path]],
) -> None:
    """Elimina los Excel temporales cuando no deben conservarse."""
    if CONSERVAR_EXCEL_TEMPORALES:
        return

    for _, archivo in archivos:
        try:
            archivo.unlink(missing_ok=True)
        except OSError as error:
            print(
                f"No se pudo eliminar {archivo.name}: {error}"
            )

    try:
        if CARPETA_TEMPORAL.exists():
            shutil.rmtree(CARPETA_TEMPORAL)
    except OSError as error:
        print(
            "No se pudo eliminar la carpeta temporal: "
            f"{error}"
        )


def main() -> None:
    navegador: webdriver.Chrome | None = None
    archivos_descargados: list[tuple[int, Path]] = []

    try:
        if ANIO_INICIAL > FECHA_CORTE.year:
            raise ValueError(
                "ANIO_INICIAL no puede ser posterior al año "
                "de FECHA_CORTE."
            )

        navegador = crear_navegador()

        for anio in range(
            ANIO_INICIAL,
            FECHA_CORTE.year + 1,
        ):
            fecha_inicio = date(anio, 1, 1)
            fecha_fin = min(
                date(anio, 12, 31),
                FECHA_CORTE,
            )

            if fecha_inicio > FECHA_CORTE:
                break

            archivo = descargar_anio(
                navegador,
                anio,
                fecha_inicio,
                fecha_fin,
            )
            archivos_descargados.append((anio, archivo))

        resultado = consolidar_archivos(
            archivos_descargados
        )

        resultado.to_csv(
            ARCHIVO_SALIDA,
            index=False,
            encoding="utf-8-sig",
        )

        print("\nProceso completado correctamente.")
        print(f"Registros finales: {len(resultado)}")
        print(
            "CSV generado en:\n"
            f"{ARCHIVO_SALIDA.resolve()}"
        )

        limpiar_temporales(archivos_descargados)

    except Exception as error:
        print(f"\nERROR: {error}")

        if navegador is not None:
            captura = Path("error_selenium.png")
            try:
                navegador.save_screenshot(str(captura))
                print(
                    "Se guardó una captura del error en:\n"
                    f"{captura.resolve()}"
                )
            except Exception:
                pass

        print(
            "Los archivos descargados se conservarán para "
            "facilitar la revisión."
        )

    finally:
        if navegador is not None:
            navegador.quit()


if __name__ == "__main__":
    main()
