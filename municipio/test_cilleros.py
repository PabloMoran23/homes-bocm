import unittest

from municipio.adapters.cilleros import PLANNING_URL, parse_planning_page
from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">12/2026</td>'
        '<td class="class_folderName">Procedimiento de prueba</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">01/12/2026</td>'
        '<a href="/preview-document/' + doc_id + '">Documento</a></tr>'
    )


class CillerosAdapterTests(unittest.TestCase):
    def test_planning_page_preserves_documents_without_inventing_dates(self):
        html = """
        <h1>PLAN GENERAL DE ORDENACIÓN URBANA</h1>
        <p>Consulta toda la documentación del plan.</p>
        <a href="/wp-content/uploads/anuncio.pdf">Anuncio de publicación en SEDE ELECTRÓNICA</a>
        <a href="https://ayuntamientodecilleros.es/wp-content/uploads/normativa.pdf">Normativa</a>
        """
        rows = parse_planning_page(html)
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(row["fecha_publicacion"] is None for row in rows))
        self.assertEqual(rows[0]["url_documento"], "https://ayuntamientodecilleros.es/wp-content/uploads/anuncio.pdf")
        self.assertEqual(rows[0]["tipo"], "PGOU")

    def test_non_urbanism_notice_is_preserved(self):
        row = parse_rows(
            _row("11111111-1111-4111-8111-111111111111", "BANDO DE FIESTAS", "Anuncios"),
            "https://cilleros.sedelectronica.es/board/",
        )[0]
        self.assertEqual(row["titulo"], "BANDO DE FIESTAS")
        self.assertEqual(row["categoria"], "Anuncios")
        self.assertEqual(row["fecha_publicacion"], "2026-12-01")
        self.assertTrue(row["id"].startswith("gestiona-"))

    def test_board_pagination_visits_next_page_and_keeps_all_categories(self):
        first = (
            '<table>' + _row("11111111-1111-4111-8111-111111111111", "BANDO DE FIESTAS", "Anuncios") + '</table>'
            '<div id="pager"><a class="more_results" href="/ajax?page=2" '
            'onclick="wicketAjaxGet(\'/ajax?page=2\')">Mostrar más</a></div>'
        )
        second = '<table>' + _row("22222222-2222-4222-8222-222222222222", "APROBACIÓN INICIAL PGOU", "Urbanismo") + '</table>'
        calls = []

        def fake_fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(
            "https://cilleros.sedelectronica.es/board/", fetch=fake_fetch,
            delay_s=0, sleep=lambda _: None,
        )
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Anuncios", "Urbanismo"})
        self.assertFalse(result.truncated)  # the second page has no continuation control


if __name__ == "__main__":
    unittest.main()
