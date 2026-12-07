import unittest
from urllib.request import Request

from municipio.adapters.nerva import NervaAyuntamientoAdapter
from municipio.gestiona_board import read_board

BOARD = "https://nerva.sedelectronica.es/board/"


def row(doc_id, title, date):
    return f'''<tr><td class="class_name"><a href="https://nerva.sedelectronica.es/preview-document/{doc_id}">{title}</a></td><td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento Genérico</td><td class="class_boardCategory">Anuncios</td><td class="class_description">Descripción</td><td class="class_dateFrom">{date}</td></tr>'''


def page(rows, more=""):
    return '<table>' + rows + '</table>' + more


class NervaAdapterTests(unittest.TestCase):
    def test_adapter_delegates_to_shared_reader(self):
        from unittest.mock import patch
        expected = read_board.__globals__["BoardResult"](BOARD, [], 0, False)
        with patch("municipio.adapters.nerva.read_board", return_value=expected) as reader:
            result = NervaAyuntamientoAdapter("nerva", {"insecure_ssl": True}).read_anuncios(BOARD)
        self.assertIs(result, expected)
        self.assertEqual(reader.call_args.args[0], BOARD)
        self.assertTrue(reader.call_args.kwargs["insecure_ssl"])

    def test_all_categories_and_next_page_are_read(self):
        first = page(
            row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo", "02/09/2026"),
            '<a class="more_results" onclick="wicketAjaxGet(\'../?page=2\')">Más</a>',
        )
        second = page(row("22222222-2222-4222-8222-222222222222", "Aviso municipal", "13/02/2025"))
        seen = []

        def fetch(request: Request) -> str:
            seen.append(request.full_url)
            return first if len(seen) == 1 else '<ajax-response>' + second + '</ajax-response>'

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(seen), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual({r["categoria"] for r in result.anuncios}, {"Anuncios"})
        self.assertEqual({r["fecha_publicacion"] for r in result.anuncios}, {"2026-09-02", "2025-02-13"})
        self.assertEqual({r["titulo"] for r in result.anuncios}, {"Convocatoria de empleo", "Aviso municipal"})
        self.assertTrue(all(r["id"].startswith("gestiona-") for r in result.anuncios))


if __name__ == "__main__":
    unittest.main()
