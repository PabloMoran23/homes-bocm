import unittest

from municipio.adapters.la_seca import BOARD_URL, LaSecaAyuntamientoAdapter, parse_plau
from municipio.gestiona_board import read_board


def _board_row(doc_id: str, title: str, description: str, more: str = "") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">' + description + '</td>'
        '<td class="class_dateFrom">05/02/2025</td>'
        '<a href="/preview-document/' + doc_id + '">Documento</a></tr>' + more
    )


class LaSecaTests(unittest.TestCase):
    def test_plau_parses_official_planning_record(self):
        self.assertEqual(LaSecaAyuntamientoAdapter.__name__, "LaSecaAyuntamientoAdapter")
        fixture = '''<table><tr><th>Libro</th><th>Instrumento</th><th>Fecha</th><th>Acuerdo</th><th>Título</th></tr>
        <tr><td>PU</td><td>NUM</td><td>03/04/2023</td><td>22/02/2023</td><td>MODIFICACIÓN Nº 1 DE LAS NUM</td>
        <td><a href="/PlanPublica/ldoc_files.do;jsessionid=abc?cDocId=123">PDF</a></td></tr></table>'''
        rows = parse_plau(fixture)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2023-04-03")
        self.assertEqual(rows[0]["url_documento"], "https://servicios.jcyl.es/PlanPublica/ldoc_files.do?cDocId=123")

    def test_shared_board_reader_preserves_non_urbanism_notice(self):
        html = '<table class="AdvertisementBoardListPanel">' + _board_row(
            "33333333-3333-3333-3333-333333333333", "Bando", "Información municipal"
        ) + '</table>'
        result = read_board(BOARD_URL, fetch=lambda request: html, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["titulo"], "Bando")
        self.assertEqual(result.anuncios[0]["descripcion"], "Información municipal")
        self.assertFalse(result.truncated)

    def test_shared_board_reader_follows_multiple_pages_and_keeps_other_subjects(self):
        first_row = _board_row("11111111-1111-1111-1111-111111111111", "Bando", "Información municipal")
        first = '<table class="AdvertisementBoardListPanel"><tbody>' + first_row + '</tbody></table>' + (
            '<a id="pager" class="more_results" onclick="wicketAjaxGet(\'../?page-token\')">Más</a>'
        )
        second_row = _board_row("22222222-2222-2222-2222-222222222222", "Bolsa de empleo", "Convocatoria de empleo")
        second = (
            '<ajax-response><component id="rows">&lt;table&gt;' + second_row + '&lt;/table&gt;</component>'
            '<component id="pager">&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;</component>'
            '</ajax-response>'
        )
        def fake_fetch(request):
            return second if "page-token" in request.full_url else first
        # The shared parser recognizes actual Gestiona preview links and
        # exercises Wicket pagination; no network call is made.
        result = read_board(BOARD_URL, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Bando", "Bolsa de empleo"})
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
