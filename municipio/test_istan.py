import unittest
from unittest.mock import patch

from municipio.adapters.istan import BOARD_URL, IstanAyuntamientoAdapter, parse_board_page


def page(title="TASA BASURA", date="16/11/2026", next_href=None):
    link = f'<a rel="next" href="{next_href}">Siguiente »</a>' if next_href else ""
    return f'''<html><h1>Tablón de Anuncios</h1><table class="grid"><tr>
    <td><span class="mobile">FECHA: </span>{date}</td>
    <td><span class="mobile">TÍTULO: </span>{title}</td>
    <td><span class="mobile">UNIDAD TRAMITADORA: </span>Hacienda</td>
    <td><span class="mobile">DESCRIPCIÓN: </span>Edicto de exposición pública</td>
    <td><form><input name="ID" value="doc-{title}" /></form></td></tr></table>{link}</html>'''


class Response:
    status_code = 200
    def __init__(self, url, text):
        self.url, self.text = url, text


class IstanBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_explicit_fields(self):
        rows, next_url = parse_board_page(page(), BOARD_URL, expected_host="sede.malaga.es")
        self.assertIsNone(next_url)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "TASA BASURA")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-16")
        self.assertEqual(rows[0]["unidad_tramitadora"], "Hacienda")
        self.assertEqual(rows[0]["descripcion"], "Edicto de exposición pública")
        self.assertTrue(rows[0]["id"].startswith("istan-board-"))

    def test_pagination_collects_all_pages(self):
        second = "https://sede.malaga.es/istan/tablon-de-anuncios/?page=2"
        pages = {BOARD_URL: page(next_href="?page=2"), second: page("BANDO DE ALCALDÍA", "17/11/2026")}
        with patch("municipio.adapters.istan.requests.get", side_effect=lambda url, **kwargs: Response(url, pages[url])):
            result = IstanAyuntamientoAdapter("istan").read_anuncios(BOARD_URL)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
