"""Deterministic parser and pagination coverage for Algaida."""
import unittest

from municipio.adapters.algaida import PLANNING_PAGES, parse_planning_pages
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name"><a href="https://ajalgaida.sedelectronica.es/preview-document/'
        f'{doc_id}" title="{title}">{title}</a></td>'
        '<td class="class_folderCode">EXP-1</td><td class="class_folderName">General</td>'
        '<td class="class_boardCategory">Anuncis</td><td class="class_description">Publicació</td>'
        '<td class="class_dateFrom">04/12/2026</td></tr>'
    )


def _more(path: str) -> str:
    return f'<div class="more_results" id="pager"><a onclick="wicketAjaxGet(\'{path}\')">Mostrar més</a></div>'


class AlgaidaAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_original_metadata(self):
        html = _row("00000000-0000-0000-0000-000000000001", "Convocatòria borsa de treball")
        rows = read_board("https://ajalgaida.sedelectronica.es/board/", fetch=lambda _request: html, sleep=lambda _: None).anuncios
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatòria borsa de treball")
        self.assertEqual(rows[0]["categoria"], "Anuncis")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertTrue(rows[0]["id"].startswith("gestiona-"))

    def test_all_ajax_pages_are_followed_and_union_is_returned(self):
        first = _row("00000000-0000-0000-0000-000000000001", "Primer") + _more("?page=2")
        second = _row("00000000-0000-0000-0000-000000000002", "Segon") + _more("?page=3")
        third = _row("00000000-0000-0000-0000-000000000003", "Tercer")
        responses = iter((first, second, third))
        visited = []

        def fetch(request):
            visited.append(request.full_url)
            return next(responses)

        result = read_board("https://ajalgaida.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(visited), 3)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Primer", "Segon", "Tercer"])
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 2)

    def test_official_planning_records_have_no_invented_dates(self):
        def page(title, pdf):
            return f'<main><h1>{title}</h1><a href="{pdf}">Descarregar</a></main>'

        rows = parse_planning_pages({
            "vigent": page("Normes Subsidiàries del Municipi d’Algaida", "/sites/cilma_algaida/files/nnss.pdf"),
            "tramit": page("Catàleg de Patrimoni del Municipi d’Algaida (Aprovació provisional)", "/sites/cilma_algaida/files/catalog.pdf"),
        })
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(row["fecha"] is None and row["fecha_publicacion"] is None for row in rows))
        self.assertTrue(all(len(row["documentos"]) == 1 for row in rows))
        self.assertEqual(set(PLANNING_PAGES), {"vigent", "tramit"})


if __name__ == "__main__":
    unittest.main()
