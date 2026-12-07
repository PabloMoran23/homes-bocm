import unittest
from unittest.mock import patch

from municipio.adapters.alegia import AlegiaAyuntamientoAdapter


class AlegiaNoticeTests(unittest.TestCase):
    def test_notice_board_keeps_non_urbanism_notice_and_attachment(self):
        page = '''<div id="content"><section class="portlet"><h2 class="portlet-title-text">Bando de la alcaldía</h2>
        <div class="journal-content-article"><p>Información pública</p><p><strong>Tema:</strong> Calendario de fiestas</p>
        <a href="/documents/1/aviso.pdf">aviso.pdf</a></div></section></div>'''
        rows = AlegiaAyuntamientoAdapter.parse_board(page)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["titulo"], "Bando de la alcaldía")
        self.assertEqual(row["categoria"], "Calendario de fiestas")
        self.assertEqual(row["adjuntos"][0]["url"], "https://www.alegia.eus/documents/1/aviso.pdf")
        self.assertIsNone(row.get("fecha_publicacion"))

    def test_employment_pagination_parses_dates_and_follows_next(self):
        first = '''<div id="content"><div class="grupos_documentales"><div class="documento_padre">
        <div class="titulo_fecha"><span class="titulo"><a href="/es/-/puesto-a">Convocatoria de empleo</a></span>
        <span class="fecha">20·06·2026</span></div><div class="descripcion">Plazo y bases</div></div></div>
        <a rel="next" href="?page=2">Siguiente</a></div>'''
        second = '''<div id="content"><div class="grupos_documentales"><div class="documento_padre">
        <div class="titulo_fecha"><span class="titulo"><a href="/es/-/puesto-b">Bolsa de empleo</a></span>
        <span class="fecha">21·06·2026</span></div><div class="descripcion">Bases</div></div></div></div>'''
        rows1, next_url = AlegiaAyuntamientoAdapter.parse_employment(first, AlegiaAyuntamientoAdapter.EMPLOYMENT)
        rows2, next2 = AlegiaAyuntamientoAdapter.parse_employment(second, "https://www.alegia.eus/es/ofertas-empleo?page=2")
        self.assertEqual(next_url, "https://www.alegia.eus/es/ofertas-empleo?page=2")
        self.assertIsNone(next2)
        self.assertEqual([r["fecha_publicacion"] for r in rows1 + rows2], ["2026-06-20", "2026-06-21"])
        self.assertNotEqual(rows1[0]["id"], rows2[0]["id"])

    def test_read_anuncios_follows_all_exposed_employment_pages(self):
        board = '''<div id="content"><section class="portlet"><h2 class="portlet-title-text">Anuncio general</h2>
        <div class="journal-content-article"><p>Bando</p></div></section></div>'''
        page1 = '''<div id="content"><div class="grupos_documentales"><div class="documento_padre"><div class="titulo_fecha"><span class="titulo"><a href="/es/-/a">Empleo A</a></span></div></div></div><a rel="next" href="?page=2">Siguiente</a></div>'''
        page2 = '''<div id="content"><div class="grupos_documentales"><div class="documento_padre"><div class="titulo_fecha"><span class="titulo"><a href="/es/-/b">Empleo B</a></span></div></div></div></div>'''
        class Response:
            def __init__(self, text): self.text = text
            def raise_for_status(self): pass
        class Session:
            def __init__(self): self.headers = {}; self.calls = []
            def get(self, url, timeout):
                self.calls.append(url)
                pages = {AlegiaAyuntamientoAdapter.BOARD: board,
                    AlegiaAyuntamientoAdapter.EMPLOYMENT: page1,
                    "https://www.alegia.eus/es/ofertas-empleo?page=2": page2}
                return Response(pages.get(url, '<div id="content"></div>'))
        session = Session()
        with patch("municipio.adapters.alegia.requests.Session", return_value=session):
            result = AlegiaAyuntamientoAdapter("alegia").read_anuncios(AlegiaAyuntamientoAdapter.BOARD)
        self.assertEqual(result.clicks, 5)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 3)


if __name__ == "__main__":
    unittest.main()
