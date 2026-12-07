import unittest
from unittest.mock import patch

from municipio.adapters.duruelo_de_la_sierra import (
    DurueloDeLaSierraAdapter,
    _read_actualidad,
    parse_actualidad,
)
from municipio.gestiona_board import BoardResult


def listing(title, date, href, pager=""):
    return f'''<form><select name="anio[value][year]"><option value="2025">2025</option><option value="2026">2026</option></select></form>
    <div class="noticias-item"><div class="created"><strong>{date}</strong></div>
    <div class="title"><h4><a href="{href}">{title}</a></h4></div></div>{pager}'''


class DurueloAdapterTests(unittest.TestCase):
    def test_parse_non_urbanism_notice_and_date(self):
        html = listing("AVISO DE FIESTAS", "Martes, 4 de Agosto de 2026", "/actualidad/aviso-fiestas")
        rows, pages, years = parse_actualidad(html, "https://www.duruelodelasierra.es/actualidad")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "AVISO DE FIESTAS")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-08-04")
        self.assertEqual(rows[0]["url"], "https://www.duruelodelasierra.es/actualidad/aviso-fiestas")
        self.assertEqual(pages, [])
        self.assertEqual(years, [2025, 2026])

    def test_archive_follows_all_pages_and_years(self):
        page0_2026 = listing("AVISO DE FIESTAS", "Martes, 4 de Agosto de 2026", "/actualidad/aviso-fiestas",
                             '<a href="/actualidad?page=1">siguiente</a>')
        page1_2026 = listing("ANUNCIO DE EMPLEO", "Lunes, 3 de Agosto de 2026", "/actualidad/anuncio-empleo")
        page0_2025 = listing("CONVOCATORIA DE AYUDA", "Viernes, 7 de Marzo de 2025", "/actualidad/ayuda")
        urls = {
            "https://www.duruelodelasierra.es/actualidad": page0_2026,
            "https://www.duruelodelasierra.es/actualidad?anio%5Bvalue%5D%5Byear%5D=2025": page0_2025,
            "https://www.duruelodelasierra.es/actualidad?anio%5Bvalue%5D%5Byear%5D=2026": page0_2026,
            "https://www.duruelodelasierra.es/actualidad?anio%5Bvalue%5D%5Byear%5D=2026&page=1": page1_2026,
        }
        visited = []

        def fetch(url):
            visited.append(url)
            return urls[url]

        rows, pages, truncated = _read_actualidad(fetch)
        self.assertFalse(truncated)
        self.assertEqual(pages, 3)
        self.assertEqual(len(rows), 3)
        self.assertTrue(any("ANUNCIO DE EMPLEO" == row["titulo"] for row in rows))
        self.assertEqual(len(visited), 3)  # discovery, other year, and second page

    def test_shared_gestiona_and_municipal_archive_union(self):
        adapter = DurueloDeLaSierraAdapter("duruelo-de-la-sierra")
        html = listing("AVISO DE FIESTAS", "Martes, 4 de Agosto de 2026", "/actualidad/aviso-fiestas")
        with patch("municipio.adapters.duruelo_de_la_sierra.read_board") as read_board_mock:
            read_board_mock.return_value = BoardResult(
                board_url="https://duruelodelasierra.sedelectronica.es/board/",
                anuncios=[{"id": "gestiona-id", "titulo": "BANDO DE PISCINAS", "fecha_publicacion": "2026-08-03",
                           "url": "https://duruelodelasierra.sedelectronica.es/preview-document/uuid"}],
                clicks=0, truncated=False,
            )
            adapter._get = lambda url: html
            result = adapter.read_anuncios("https://duruelodelasierra.sedelectronica.es/board/")
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertIn("BANDO DE PISCINAS", [row["titulo"] for row in result.anuncios])
        read_board_mock.assert_called_once()


if __name__ == "__main__":
    unittest.main()
