import unittest
from urllib.request import Request

from municipio.adapters.villalba_del_alcor import parse_municipal_page
from municipio.gestiona_board import read_board


def _row(document_id: str, title: str) -> str:
    return (
        '<tr class="x"><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td><a href="/preview-document/' + document_id + '">documento</a></td></tr>'
    )


class VillalbaDelAlcorTests(unittest.TestCase):
    def test_notice_parser_keeps_non_urbanism_notice_and_attachment(self):
        page = '''<!doctype html><div id="content-interior"><h2>Anuncios</h2>
          <div class="notice"><p>ANUNCIO DE CONVOCATORIA DE EMPLEO PÚBLICO.</p>
          <a href="/export/sites/villalba/es/.galleries/anuncios/convocatoria.pdf">Bases convocatoria</a></div>
          </div>'''
        rows = parse_municipal_page(
            page,
            "https://www.villalbadelalcor.es/es/ayuntamiento/otros/",
            "anuncios_municipales",
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "anuncios_municipales")
        self.assertEqual(rows[0]["url_documento"], "https://www.villalbadelalcor.es/export/sites/villalba/es/.galleries/anuncios/convocatoria.pdf")
        self.assertTrue(rows[0]["id"].startswith("villalba-alcor-"))

    def test_shared_board_reader_follows_next_page_without_filtering(self):
        board_url = "https://villalbadelalcor.sedelectronica.es/board/"
        first = (
            '<table>' + _row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo")
            + '</table><a class="more_results" href="#" '
            'onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a>'
        )
        second = '<table>' + _row("00000000-0000-0000-0000-000000000002", "Aprobación definitiva del presupuesto") + '</table>'
        responses = {board_url: first, "https://villalbadelalcor.sedelectronica.es/next-page": second}
        visited = []

        def fetch(request: Request) -> str:
            visited.append(request.full_url)
            return responses[request.full_url]

        result = read_board(board_url, fetch=fetch, sleep=lambda _delay: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(visited), 2)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {
            "Convocatoria de empleo", "Aprobación definitiva del presupuesto"
        })


if __name__ == "__main__":
    unittest.main()
