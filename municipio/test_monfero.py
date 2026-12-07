from __future__ import annotations

import tempfile
import unittest
from unittest.mock import patch

from municipio.adapters.monfero import BOARD_URL, MonferoAyuntamientoAdapter, parse_list_page


def notice_card(category: str, day: str, title: str, filename: str) -> str:
    return f'''<div class="noticia"><h3><a href="/sxc/es/informacion/tablon/2026/{filename}.html">{category}</a></h3>
    <p class="fecha">{day}</p><p>{title}</p></div>'''


PAGE_1 = f'''<html><body>{notice_card("EMPLEO", "02/12/2026", "BASES PRAZA TRABALLADOR/A SOCIAL", "ANUNCIO_1")}
<nav class="pagination"><a href="{BOARD_URL}?page=1">1</a><a href="{BOARD_URL}?page=2">2</a></nav></body></html>'''
PAGE_2 = f'''<html><body>{notice_card("SERVIZOS ECONÓMICOS", "01/12/2026", "APROBACIÓN INICIAL ORZAMENTO 2027", "ANUNCIO_2")}
<nav class="pagination"><a href="{BOARD_URL}?page=1">1</a><a href="{BOARD_URL}?page=2">2</a></nav></body></html>'''


def detail(title: str, expediente: str, attachment: str) -> str:
    return f'''<html><body><div class="article"><contenido><p>EXP: {expediente}</p><p>{title}</p></contenido>
    <div class="listado-pag"><a title="{attachment}" href="/sxc/export/sites/monfero/recursos/downloads/Tablon/2026/{attachment}.pdf">PDF</a></div>
    </div></body></html>'''


class MonferoParserTests(unittest.TestCase):
    def test_employment_notice_is_retained_and_dates_are_iso(self):
        rows, pages = parse_list_page(PAGE_1, BOARD_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "EMPLEO")
        self.assertEqual(rows[0]["titulo"], "BASES PRAZA TRABALLADOR/A SOCIAL")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(len(pages), 2)

    def test_reader_visits_all_exposed_pages_and_keeps_non_urbanism_rows(self):
        pages = {
            BOARD_URL: PAGE_1,
            BOARD_URL + "?page=2": PAGE_2,
            "https://sede.monfero.es/sxc/es/informacion/tablon/2026/ANUNCIO_1.html": detail(
                "BASES PRAZA TRABALLADOR/A SOCIAL", "2026/EXP/01", "Bases.pdf"),
            "https://sede.monfero.es/sxc/es/informacion/tablon/2026/ANUNCIO_2.html": detail(
                "APROBACIÓN INICIAL ORZAMENTO 2027", "2026/EXP/02", "Orzamento.pdf"),
        }

        class Response:
            def __init__(self, text: str):
                self.text = text

            def raise_for_status(self):
                return None

        class FakeSession:
            def __init__(self):
                self.headers = {}

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def get(self, url, **kwargs):
                return Response(pages[url])

            def post(self, url, **kwargs):
                self.post_data = kwargs["data"]
                return Response(PAGE_1 + PAGE_2)

        with tempfile.TemporaryDirectory() as evidence_dir:
            adapter = MonferoAyuntamientoAdapter("monfero", {
                "request_delay_s": 0, "evidence_dir": evidence_dir, "probe_legacy_archive": False,
            })
            with patch("municipio.adapters.monfero.requests.Session", side_effect=FakeSession):
                result = adapter.read_anuncios(BOARD_URL)

        self.assertFalse(result.truncated)
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"EMPLEO", "SERVIZOS ECONÓMICOS"})
        self.assertEqual({row["expediente"] for row in result.anuncios}, {"2026/EXP/01", "2026/EXP/02"})
        self.assertTrue(all(row["adjuntos"] for row in result.anuncios))
        self.assertGreaterEqual(result.clicks, 2)


if __name__ == "__main__":
    unittest.main()
