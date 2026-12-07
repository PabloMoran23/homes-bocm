import unittest

from municipio.adapters.cocentaina import CocentainaAyuntamientoAdapter
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://cocentaina.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_dateFrom">02/12/2026</td>'
        '<td><a href="https://cocentaina.sedelectronica.es/preview-document/' + doc_id + '">doc</a></td></tr>'
    )


class CocentainaAdapterTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_with_original_category_and_date(self):
        doc_id = "dd036c25-b5f3-4b1d-889e-53c5b5151fc6"
        records = parse_rows(row(doc_id, "Convocatoria de empleo público", "Empleo"), BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["categoria"], "Empleo")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(records[0]["url"], "https://cocentaina.sedelectronica.es/preview-document/" + doc_id)

    def test_shared_reader_visits_next_page_and_unions_rows(self):
        doc_a = "dd036c25-b5f3-4b1d-889e-53c5b5151fc6"
        doc_b = "526e0a7d-9392-4972-84b9-4ced9dae4709"
        first = '<table>' + row(doc_a, "Convocatoria de empleo", "Empleo") + '</table>' + (
            '<a class="more_results" href="/ajax?page=2" '
            'onclick="wicketAjaxGet(\'/ajax?page=2\')">Más</a>'
        )
        second = '<table>' + row(doc_b, "Edicto fiscal", "Bandos") + '</table>'
        visited = []

        def fake_fetch(request):
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(visited), 2)
        self.assertEqual(result.clicks, 1)
        self.assertEqual({r["documento_id"] for r in result.anuncios}, {doc_a, doc_b})
        self.assertEqual({r["categoria"] for r in result.anuncios}, {"Empleo", "Bandos"})

    def test_adapter_class_is_configurable(self):
        adapter = CocentainaAyuntamientoAdapter("cocentaina")
        self.assertEqual(adapter.base_url, "https://cocentaina.sedelectronica.es/")
