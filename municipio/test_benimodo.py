import unittest

from municipio.gestiona_board import read_board
from municipio.adapters.benimodo import BenimodoAyuntamientoAdapter


def _row(doc_id: str, title: str, category: str, procedure: str = "") -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + doc_id + '">' + title + '</a></td>'
        '<td class="class_folderCode">EXP-1</td><td class="class_folderName">' + procedure + '</td>'
        '<td class="class_boardCategory">' + category + '</td><td class="class_description">Detalle</td>'
        '<td class="class_dateFrom">03/12/2026</td></tr>'
    )


class BenimodoBoardTests(unittest.TestCase):
    def test_planning_catalogue_record_has_no_inferred_dates(self):
        adapter = BenimodoAyuntamientoAdapter("benimodo", base_url="https://benimodo.sedelectronica.es")
        records = adapter.parse_projects("<h1>Urbanisme</h1><a>Pla General de Ordenació Urbana</a>")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["codigo_ine"], "46063")
        self.assertIsNone(records[0]["fecha_publicacion"])
        self.assertEqual(records[0]["url_documento"], "https://transparencia.benimodo.es/download/245/normes-urbanistiques/1537/normas-urbanisticas.pdf")

    def test_reads_non_urbanism_notice_and_ajax_next_page(self):
        first = (
            '<table><tbody>' + _row("11111111-1111-4111-8111-111111111111", "EDICTE OBRES", "Edictes")
            + '</tbody></table><a class="more_results" href="#" onclick="wicketAjaxGet(\'/next\')">Mostrar més</a>'
        )
        second = '<table><tbody>' + _row(
            "22222222-2222-4222-8222-222222222222", "AJUDES ESTUDIANTS", "Ajudes i Subvencions", "Concessió de Subvencions"
        ) + '</tbody></table>'
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else '<ajax-response><component id="x"></component>' + second + '</ajax-response>'

        result = read_board(
            "https://benimodo.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None, delay_s=0
        )
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        non_urbanism = next(row for row in result.anuncios if row["titulo"] == "AJUDES ESTUDIANTS")
        self.assertEqual(non_urbanism["categoria"], "Ajudes i Subvencions")
        self.assertEqual(non_urbanism["procedimiento"], "Concessió de Subvencions")
        self.assertEqual(non_urbanism["fecha_publicacion"], "2026-12-03")
        self.assertEqual(non_urbanism["url"], "https://benimodo.sedelectronica.es/preview-document/22222222-2222-4222-8222-222222222222")


if __name__ == "__main__":
    unittest.main()
