import unittest
from unittest.mock import patch

from municipio.adapters.cobeja import BANDOS_URL, OFERTAS_URL, CobejaAyuntamientoAdapter, parse_bandos
from municipio.gestiona_board import BoardResult


PAGE_ONE = '''<html><div id="itemListPrimary"><div class="catItemView"><h3 class="catItemTitle">BANDO APERTURA PISCINA MUNICIPAL</h3><div class="catItemAttachments"><a href="/pool.pdf">Bando PDF</a></div></div></div><a href="?start=1">Siguiente</a></html>'''
PAGE_TWO = '''<html><div id="itemListPrimary"><div class="catItemView"><h3 class="catItemTitle">BANDO INFORMACIÓN REVISIÓN CATASTRAL (06 AGOSTO 2012)</h3></div></div></html>'''
OFFER_PAGE = '''<html><div id="itemListPrimary"><div class="catItemView"><h3 class="catItemTitle">BANDO APERTURA PISCINA MUNICIPAL</h3><div class="catItemAttachments"><a href="/pool.pdf">Bando PDF</a></div></div></div></html>'''


class CobejaNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_and_attachment_are_preserved(self):
        rows = parse_bandos(PAGE_ONE, "https://www.aytocobeja.es/index.php/el-ayuntamiento/bandos-municipales")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "BANDO APERTURA PISCINA MUNICIPAL")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://www.aytocobeja.es/pool.pdf")
        self.assertNotIn("fecha_documentada", rows[0])

    def test_explicit_title_date_is_iso(self):
        rows = parse_bandos(PAGE_TWO, "https://www.aytocobeja.es/index.php/el-ayuntamiento/bandos-municipales")
        self.assertEqual(rows[0]["fecha_documentada"], "2012-08-06")

    def test_reader_visits_all_archive_pages_and_unions_shared_board(self):
        adapter = CobejaAyuntamientoAdapter("cobeja")
        pages = {
            BANDOS_URL: PAGE_ONE,
            BANDOS_URL + "?start=1": PAGE_TWO,
            OFERTAS_URL: OFFER_PAGE,
        }
        board_row = {"id": "gestiona-test", "titulo": "CONVOCATORIA", "categoria": "Empleo Público"}
        board = BoardResult("https://cobeja.sedelectronica.es/board/", [board_row], 2, False)
        visited = []

        def fetch(url):
            visited.append(url)
            return pages[url]

        with patch("municipio.adapters.cobeja.read_board", return_value=board):
            result = adapter.read_anuncios("https://cobeja.sedelectronica.es/board/", fetch=fetch)
        self.assertEqual(len(visited), 3)
        self.assertEqual(result.clicks, 3)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 3)
        duplicate = next(row for row in result.anuncios if row.get("titulo") == "BANDO APERTURA PISCINA MUNICIPAL")
        self.assertEqual(duplicate["fuentes_listado"], ["bandos_municipales_ayuntamiento", "ofertas_empleo_ayuntamiento"])


if __name__ == "__main__":
    unittest.main()
