import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.santa_marina_del_rey import (
    ARCHIVE_URL,
    GESTIONA_BOARD,
    SantaMarinaDelReyAyuntamientoAdapter,
    parse_archive_page,
    parse_planning_page,
)
from municipio.gestiona_board import BoardResult


def archive_card(title, href, published, next_link=""):
    return f"""<html><body><h3><a href="{href}">{title}</a></h3>
    <div>Fecha de publicación: {published}</div>{next_link}</body></html>"""


class Response:
    def __init__(self, text):
        self.text = text
        self.content = text.encode("utf-8")

    def raise_for_status(self):
        return None


class SantaMarinaDelReyTests(unittest.TestCase):
    def test_archive_pagination_and_non_urbanism_notice(self):
        first_url = ARCHIVE_URL
        page1 = archive_card(
            "Bando perros",
            "/_contenidos/tablon-de-anuncios/2020/Bando_perros.html",
            "Fri Aug 14 00:00:00 CEST 2020",
            '<a href="?page=2">Siguiente »</a>',
        )
        page2 = archive_card(
            "Plaza de administrativo con carácter temporal",
            "/_contenidos/tablon-de-anuncios/2017/administrativo.html",
            "Wed May 03 00:00:00 CEST 2017",
        )
        first, next_url = parse_archive_page(page1, first_url)
        second, no_next = parse_archive_page(page2, first_url + "?page=2")

        self.assertEqual(len(first), 1)
        self.assertEqual(first[0]["titulo"], "Bando perros")
        self.assertEqual(first[0]["fecha_publicacion"], "2020-08-14")
        self.assertEqual(next_url, ARCHIVE_URL + "?page=2")
        self.assertEqual(second[0]["fecha_publicacion"], "2017-05-03")
        self.assertIsNone(no_next)

    def test_read_anuncios_unions_gestiona_and_all_archive_pages(self):
        detail1 = "https://www.aytosantamarinadelrey.es/_contenidos/bando.html"
        detail2 = "https://www.aytosantamarinadelrey.es/_contenidos/empleo.html"
        pages = {
            "https://www.aytosantamarinadelrey.es/ayuntamiento/tablon-de-anuncios/":
                '<a href="/ayuntamiento/tablon-de-anuncios/indexOld.html">Archivo</a>'
                '<a href="https://aytosantamarinadelrey.sedelectronica.es/board">Tablón</a>',
            ARCHIVE_URL: archive_card(
                "Bando perros", "/_contenidos/bando.html", "Fri Aug 14 00:00:00 CEST 2020",
                '<a href="?page=2">Siguiente »</a>',
            ),
            ARCHIVE_URL + "?page=2": archive_card(
                "Plaza de administrativo", "/_contenidos/empleo.html", "Wed May 03 00:00:00 CEST 2017"
            ),
            detail1: '<div id="content"><h2>Bando perros</h2><div class="message">'
                     '<strong>Fecha de publicación: </strong>Fri Aug 14 00:00:00 CEST 2020'
                     '<h4>Documentos de descarga</h4><ul><li class="descarga">'
                     '<a href="/export/bando.pdf">Bando</a></li></ul></div></div>',
            detail2: '<div id="content"><h2>Plaza de administrativo</h2>'
                     '<div class="message"><strong>Fecha de publicación: </strong>'
                     'Wed May 03 00:00:00 CEST 2017</div></div>',
        }

        def fake_get(url, **kwargs):
            if url not in pages:
                raise AssertionError(f"Unexpected URL {url}")
            return Response(pages[url])

        board_result = BoardResult(
            board_url=GESTIONA_BOARD,
            anuncios=[{"id": "gestiona-test", "url": "https://sede.example/notice/1", "titulo": "Subvención"}],
            clicks=0,
            truncated=False,
        )
        adapter = SantaMarinaDelReyAyuntamientoAdapter("santa-marina-del-rey", {"http_get": fake_get})
        with patch("municipio.adapters.santa_marina_del_rey.read_board", return_value=board_result):
            result = adapter.read_anuncios(GESTIONA_BOARD)

        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 3)
        by_title = {row["titulo"]: row for row in result.anuncios}
        self.assertIn("Subvención", by_title)
        self.assertEqual(by_title["Bando perros"]["adjuntos"][0]["url"],
                         "https://www.aytosantamarinadelrey.es/export/bando.pdf")
        self.assertEqual(by_title["Bando perros"]["fuente_original"], "archivo_municipal")
        self.assertEqual(by_title["Subvención"]["fuente_original"], "gestiona")
        self.assertIn("Plaza de administrativo", by_title)

    def test_planning_inventory_dates_and_archive_records(self):
        html = """<html><table><tr><th>Instrumento</th><th>Fecha</th></tr>
        <tr><td>PU</td><td>NUM</td><td>20/11/2015</td><td>30/04/2015</td>
        <td>NORMAS URBANÍSTICAS MUNICIPALES</td><td>
        <a href="/PlanPublica/openDocuIndice.do;jsessionid=abc?cDocId=292415">abrir</a>
        <a href="/PlanPublica/ldoc_files.do;jsessionid=abc?cDocId=292415">archivos</a></td></tr>
        </table></html>"""
        rows = parse_planning_page(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2015-11-20")
        self.assertEqual(rows[0]["fecha_acuerdo"], "2015-04-30")
        self.assertEqual(rows[0]["url_documento"],
                         "https://servicios.jcyl.es/PlanPublica/openDocuIndice.do?cDocId=292415")


if __name__ == "__main__":
    unittest.main()
