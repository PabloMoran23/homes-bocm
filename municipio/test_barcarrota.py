import unittest
from unittest.mock import patch

from municipio.adapters.barcarrota import (
    BarcarrotaAyuntamientoAdapter,
    parse_archive_page,
    parse_bop_page,
)
from municipio.gestiona_board import BoardResult


class Response:
    def __init__(self, url, text):
        self.url = url
        self.text = text

    def raise_for_status(self):
        return None


class BarcarrotaArchiveTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_source_date(self):
        html = '''<div id="contenido"><div>30-04-2026 . <a href="ver.php?pag=1629">Solicitud preinscripción Escuela Infantil</a></div>
        <a href="tablon.php?ini=10">2</a></div>'''
        rows, pages = parse_archive_page("https://barcarrota.es/tablon.php", html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Solicitud preinscripción Escuela Infantil")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-04-30")
        self.assertEqual(rows[0]["id"], "barcarrota-archivo-1629")
        self.assertEqual(rows[0]["source_url"], "https://barcarrota.es/ver.php?pag=1629")
        self.assertIn("https://barcarrota.es/tablon.php?ini=10", pages)

    def test_parser_uses_numbered_pages_and_noncanonical_last_offset(self):
        html = '''<div id="contenido">
        <a href="tablon.php?ini=20">3</a>
        <a href="tablon.php?ini=30">Siguientes</a>
        <a href="tablon.php?ini=118&amp;pag=13">Última [Pág 13]</a></div>'''
        _, pages = parse_archive_page("https://barcarrota.es/tablon.php", html)
        self.assertEqual(pages, [
            "https://barcarrota.es/tablon.php?ini=20",
            "https://barcarrota.es/tablon.php?ini=118&pag=13",
        ])

    def test_dedicated_municipal_bop_listing_preserves_non_urban_notice(self):
        html = '''<ul><li>04-12-26 <a title="[4826/2026] Acuerdo municipal" href="https://www.dip-badajoz.es/bop/ventana_anuncio.php?id_anuncio=165566&amp;FechaSolicitada=202612040000">Acuerdo municipal</a></li></ul>'''
        rows = parse_bop_page("https://barcarrota.es/bop.php", html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "barcarrota-bop-165566")
        self.assertEqual(rows[0]["titulo"], "Acuerdo municipal")
        self.assertEqual(rows[0]["expediente"], "4826/2026")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(rows[0]["archivo_url"], "https://barcarrota.es/bop.php")

    def test_archive_pagination_is_followed_and_union_is_returned(self):
        pages = {
            "https://barcarrota.es/tablon.php": '<div id="contenido"><a href="ver.php?pag=1">Aviso municipal</a><a href="tablon.php?ini=10">2</a><a href="tablon.php?ini=20">3</a><a href="tablon.php?ini=18&amp;pag=3">Última</a></div>',
            "https://barcarrota.es/tablon.php?ini=10": '<div id="contenido"><a href="ver.php?pag=2">Bases de subvención</a><a href="tablon.php?ini=20">3</a><a href="tablon.php?ini=18&amp;pag=3">Última</a></div>',
            "https://barcarrota.es/tablon.php?ini=20": '<div id="contenido"><a href="ver.php?pag=3">Aviso final</a><a href="tablon.php?ini=18&amp;pag=3">Última</a></div>',
            "https://barcarrota.es/tablon.php?ini=18&pag=3": '<div id="contenido"><a href="ver.php?pag=3">Aviso final</a></div>',
        }

        def fake_get(url, **kwargs):
            url = str(url)
            if url == "https://barcarrota.sedelectronica.es/board/":
                raise AssertionError("shared board is patched separately")
            return Response(url, pages.get(url, '<span><strong>Descripción:</strong> detalle del anuncio</span>'))

        with patch("municipio.adapters.barcarrota.read_board", return_value=BoardResult(
            "https://barcarrota.sedelectronica.es/board/", [], 1, False
        )), patch("municipio.adapters.barcarrota.requests.get", side_effect=fake_get):
            adapter = BarcarrotaAyuntamientoAdapter("barcarrota")
            result = adapter.read_anuncios("https://barcarrota.sedelectronica.es/board/")
        self.assertEqual({row["id"] for row in result.anuncios}, {
            "barcarrota-archivo-1", "barcarrota-archivo-2", "barcarrota-archivo-3"
        })
        self.assertEqual(result.clicks, 6)  # Gestiona + four archive pages + municipal BOP list
        self.assertFalse(result.truncated)
        self.assertTrue(all(row.get("descripcion") == "detalle del anuncio" for row in result.anuncios))


if __name__ == "__main__":
    unittest.main()
