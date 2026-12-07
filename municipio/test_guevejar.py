import unittest
from unittest.mock import patch

from municipio.adapters.guevejar import GuevejarAyuntamientoAdapter, parse_municipal_archive
from municipio.gestiona_board import BoardResult


class GuevejarTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = '''<div class="tablon-card"><div class="tablon-type">Aviso</div>
        <h5>PISCINA MUNICIPAL</h5><p class="small">12/06/2026</p>
        <p class="text-truncate-3">Horario de apertura y bonos.</p>
        <a href="single_tablon_anuncio.php?id=59">Ver documento</a></div>'''
        row, = parse_municipal_archive(html)
        self.assertEqual(row["titulo"], "PISCINA MUNICIPAL")
        self.assertEqual(row["categoria"], "Aviso")
        self.assertEqual(row["fecha_publicacion"], "2026-06-12")
        self.assertEqual(row["url"], "https://ayuntamientoguevejar.com/single_tablon_anuncio.php?id=59")

    @patch("municipio.adapters.guevejar.requests.Session")
    @patch("municipio.adapters.guevejar.read_board")
    def test_unions_paginated_gestiona_rows_and_web_archive(self, read, session_class):
        # A nonzero click and records from separate Gestiona pages model the
        # shared reader's pagination contract; the web archive adds another feed.
        read.return_value = BoardResult("https://guevejar.sedelectronica.es/board/", [
            {"id": "gestiona-a", "titulo": "NOMBRAMIENTO", "url": "https://guevejar.sedelectronica.es/preview-document/a"},
            {"id": "gestiona-b", "titulo": "ORDENANZA", "url": "https://guevejar.sedelectronica.es/preview-document/b"},
        ], clicks=1, truncated=False)
        cards = ''.join(f'<div class="tablon-card"><div class="tablon-type">Aviso</div><h5>{"PISCINA MUNICIPAL" if i == 0 else "AVISO " + str(i)}</h5><p class="small">12/06/2026</p><a href="single_tablon_anuncio.php?id={59+i}">Ver documento</a></div>' for i in range(50))
        response = type("Response", (), {
            "status_code": 200,
            "url": "https://ayuntamientoguevejar.com/tablon_anuncios.php",
            "text": cards,
            "raise_for_status": lambda self: None,
        })()
        session_class.return_value.get.return_value = response
        result = GuevejarAyuntamientoAdapter("guevejar").read_anuncios("https://guevejar.sedelectronica.es/board/")
        ids = {r["id"] for r in result.anuncios}
        self.assertTrue({"gestiona-a", "gestiona-b", "guevejar-webtablon-59"}.issubset(ids))
        self.assertEqual(result.clicks, 2)
        self.assertTrue(result.truncated)  # deliberately no false completeness assertion for filtered views


if __name__ == "__main__":
    unittest.main()
