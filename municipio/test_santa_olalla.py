from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters import santa_olalla


PAGE_ONE = """
<html><head><title>Ayuntamiento de Santa Olalla - Bandos Municipales</title></head><body>
 <a href="/index.php/bandos-municipales?download=479:20240617-publicacion-bando-corte-agua">20240617_Publicación_Bando_CORTE DE AGUA.pdf</a>
 <a href="/index.php/bandos-municipales?download=479:20240617-publicacion-bando-corte-agua">Descarga</a>
 <a href="/index.php/tu-ayuntamiento/bandos-municipales?start=20">Siguiente</a>
</body></html>
"""
PAGE_TWO = """
<html><head><title>Ayuntamiento de Santa Olalla - Bandos Municipales</title></head><body>
 <a href="/index.php/bandos-municipales?download=45:anuncio-monitor-aula">2015 Anuncio Monitor Aula de Mayores.pdf</a>
</body></html>
"""
EMPLOYMENT_PAGE = """
<html><body><div class="item-page"><div itemprop="articleBody">
 <h4>Convocatoria de empleo público</h4>
 <p><a href="/index.php/empleo?download=479:convocatoria">20260831_Publicación_Anuncio.pdf</a></p>
</div></div></body></html>
"""


class _Response:
    def __init__(self, url: str, text: str):
        self.url = url
        self.text = text

    def raise_for_status(self):
        return None


class _Session:
    def __init__(self):
        self.headers = {}
        self.visited = []

    def get(self, url, timeout):
        self.visited.append(url)
        if "oficina-municipal-de-ayuda-al-desempleado" in url:
            return _Response(url, EMPLOYMENT_PAGE)
        if "start=20" in url or "limitstart=20" in url:
            return _Response(url, PAGE_TWO)
        return _Response(url, PAGE_ONE)


class SantaOlallaAdapterTest(unittest.TestCase):
    def test_archive_parser_keeps_non_urbanism_notice_and_date(self):
        rows, next_url = santa_olalla.parse_bandos_page(PAGE_ONE, santa_olalla.BANDOS_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "santaolalla-web-bando-479")
        self.assertEqual(rows[0]["fecha_publicacion"], "2024-06-17")
        self.assertIn("CORTE", rows[0]["titulo"].upper())
        self.assertEqual(next_url, santa_olalla.BANDOS_URL + "?start=20")

    def test_reader_visits_archive_pages_and_unions_all_sources(self):
        session = _Session()
        board_result = santa_olalla.BoardResult(
            board_url=santa_olalla.BOARD_URL,
            anuncios=[{"id": "gestiona-board-1", "titulo": "Lista de candidatos a jurado"}],
            clicks=0,
            truncated=False,
        )
        adapter = santa_olalla.SantaOlallaAdapter("santa-olalla", config={"request_delay_s": 0})
        with patch.object(santa_olalla, "read_board", return_value=board_result), patch.object(
            santa_olalla.requests, "Session", return_value=session
        ):
            result = adapter.read_anuncios(santa_olalla.BOARD_URL)

        self.assertEqual(len(session.visited), 3)
        self.assertIn("start=20", session.visited[1])
        self.assertEqual({row["id"] for row in result.anuncios}, {
            "gestiona-board-1", "santaolalla-web-bando-479", "santaolalla-web-bando-45",
        })
        duplicate = next(row for row in result.anuncios if row["id"] == "santaolalla-web-bando-479")
        self.assertEqual(len(duplicate["fuentes"]), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(
            next(row for row in result.anuncios if row["id"].endswith("-45"))["fecha_publicacion"],
            None,
        )

    def test_employment_mirror_captures_heading_and_attachment(self):
        rows, next_url = santa_olalla.parse_employment_page(EMPLOYMENT_PAGE, santa_olalla.EMPLOYMENT_URL)
        self.assertIsNone(next_url)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Empleo municipal")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-08-31")
        self.assertEqual(rows[0]["id"], "santaolalla-web-empleo-479")
        self.assertEqual(rows[0]["adjuntos"][0]["titulo"], "20260831_Publicación_Anuncio.pdf")

    def test_planning_inventory_page_preserves_documents_without_inventing_dates(self):
        html = """
        <html><head><title>Ayuntamiento de Santa Olalla - MODIFICACIÓN PUNTUAL Nº 6 NNSS - Area Urbanismo</title></head>
        <body><a href="?download=264:modificacion">MODIFICACION PUNTUAL Nº 6-firmado.pdf</a>
        <a href="?download=264:modificacion">Descarga</a></body></html>
        """
        row = santa_olalla.parse_planning_page(html, "https://www.santaolalla.es/index.php/urbanismo/modificacion")
        self.assertEqual(row["codigo_ine"], "45158")
        self.assertEqual(row["fecha_publicacion"], None)
        self.assertEqual(len(row["documentos"]), 1)
        self.assertEqual(row["documentos"][0]["titulo"], "MODIFICACION PUNTUAL Nº 6-firmado.pdf")


if __name__ == "__main__":
    unittest.main()
