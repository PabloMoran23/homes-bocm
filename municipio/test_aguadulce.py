"""Deterministic tests for Aguadulce's shared Gestiona announcement capture."""
import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://aguadulce.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return f'''<tr><td class="class_name"><a href="https://aguadulce.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_boardCategory"><span>{category}</span></td><td class="class_description">Detalle</td></tr>'''


def page(contents: str, more: bool) -> str:
    button = '<a class="more_results" onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a>' if more else ""
    return f'<table class="AdvertisementBoardListPanel">{contents}</table>{button}'


class AguadulceBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice(self):
        html = page(row("11111111-1111-4111-8111-111111111111", "Bando de fiestas locales", "Bandos"), False)
        result = read_board(BOARD, fetch=lambda request: html, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["titulo"], "Bando de fiestas locales")
        self.assertEqual(result.anuncios[0]["categoria"], "Bandos")
        self.assertFalse(result.truncated)

    def test_follows_all_pages(self):
        first = page(row("11111111-1111-4111-8111-111111111111", "Bando"), True)
        second = page(row("22222222-2222-4222-8222-222222222222", "Aprobación inicial del PGOU", "Urbanismo"), False)
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["titulo"], "Aprobación inicial del PGOU")


if __name__ == "__main__":
    unittest.main()
