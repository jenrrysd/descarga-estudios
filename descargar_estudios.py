import pandas as pd
import csv
from pathlib import Path
from playwright.sync_api import sync_playwright, TimeoutError

URL = "https://clinicaprovidencia.actualpacs.com/actualpacs/studies"
EXCEL = "pacientes.xlsx"

DESCARGAS = Path("descargas")
LOG = Path("logs/progreso.csv")

DESCARGAS.mkdir(exist_ok=True)
LOG.parent.mkdir(exist_ok=True)

df = pd.read_excel(EXCEL)
dnis = df["DNI"].astype(str).tolist()

with sync_playwright() as p:

    browser = p.chromium.launch(headless=False)
    context = browser.new_context(accept_downloads=True)
    page = context.new_page()

    page.goto(URL)

    input("Haz login manual, click en Entrar, una vez adentro recién presiona ENTER...")
    # Configurar filtro de fecha
    fecha_select = page.locator('select[name="other_date"]')
    fecha_select.select_option("180")
    page.wait_for_timeout(5000)

    for dni in dnis:

        try:
            print(f"---------------------")
            print(f"Procesando DNI: {dni}")

            # Campo ID paciente
            id_input = page.locator('input[name="patient.pat_id"]')   # reemplazar con selector real

            # Limpiar búsqueda anterior
            id_input.fill("")

            # Escribir DNI
            id_input.fill(dni)

            # ENTER para buscar
            id_input.press("Enter")

            # Esperar actualización tabla
            page.wait_for_timeout(9000)

            filas = page.locator("table tbody tr")

            if filas.count() == 0:

                estado = "NO ENCONTRADO"

            else:

                filas_con_zip = page.locator("table tbody tr:has-text('ZIP')")
                cantidad = filas_con_zip.count()

                if cantidad == 0:

                    print(f"DNI NO ENCONTRADO: {dni}")
                    estado = "NO ENCONTRADO"

                else:

                    print(f"Se encontraron {cantidad} estudios para el DNI:{dni}")

                    for i in range(cantidad):

                        print(f"Descargando estudio {i+1}/{cantidad} del DNI: {dni}")

                        with page.expect_download(timeout=900000) as download_info:
                            filas_con_zip.nth(i).locator("text=ZIP").click()

                        download = download_info.value

                        download.save_as(
                            DESCARGAS / download.suggested_filename
                        )

                    estado = f"{cantidad} ESTUDIOS DESCARGADOS"

            # Limpiar búsqueda para siguiente paciente
            id_input.fill("")
            id_input.press("Enter")

        except TimeoutError:
            estado = "TIMEOUT DESCARGA"

        except Exception as e:
            estado = f"ERROR: {str(e)}"

        with open(LOG, "a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([dni, estado])

    browser.close()