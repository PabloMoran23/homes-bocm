import unittest

from municipio.gestiona_board import read_board
from municipio.adapters.belmonte_de_miranda import parse_planning_documents, parse_rpgur_record


def _row(title: str, uid: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_dateFrom">02/12/2026</td>'
        '<td><a href="/preview-document/' + uid + '">Ver</a></td></tr>'
    )


class BelmonteAdapterTests(unittest.TestCase):
    def test_planning_inventory_keeps_document_links_and_no_inferred_dates(self):
        page = ('<a href="/documents/249063/1683575/DP+PGO.pdf/'
                'b480455b-a77a-4cb1-834c-d0713a54f96a?t=1">'
                'Memoria, Documento de Prioridades del Plan General de Ordenación</a>')
        rows = parse_planning_documents(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], None)
        self.assertTrue(rows[0]["url_documento"].startswith("https://www.belmontedemiranda.es/documents/"))

    def test_rpgur_current_plan_date_is_the_explicit_text_refund_publication(self):
        page = ('<p>Denominación : Normas Subsidiarias de Planeamiento Municipal de Belmonte de Miranda - vigentes '
                'Expediente : OT-178/98 Otros expte. : C-0926/86 Estado : Vigente Redactor : DOLMEN '
                'acuerdo aprobación definitiva : 15/02/2000 '
                'publicación BOPA aprobación definitiva : 11/04/2000 '
                'publicación BOPA Texto Refundido : 13/02/2001</p>'
                '<a href="https://sede.asturias.es/bopa/2001/02/13/20010213.pdf">13/02/2001</a>')
        row = parse_rpgur_record(page)
        self.assertEqual(row["fase"], "Vigente")
        self.assertEqual(row["fecha_aprob"], "2000-02-15")
        self.assertEqual(row["fecha_publicacion"], "2000-04-11")
        self.assertEqual(row["fecha_texto_refundido"], "2001-02-13")

    def test_non_urbanism_notice_is_kept_across_board_pages(self):
        first_id = "5395989c-4cd8-458b-b551-fe51480dbb9f"
        second_id = "71120b9f-1b15-40e6-b479-caadd883b715"
        first = (
            '<table id="table"><tbody>' + _row("DECRETO 2026-0201 [Resolución de Alcaldia Propuesta Contratacion Plan de Empleo 2026]", first_id) +
            '</tbody></table><a class="more_results" href="/more" onclick="wicketAjaxGet(\'/more\')">Mostrar más</a>'
        )
        second = '<table id="table"><tbody>' + _row("DECRETO 2026-0188 [Lista Plan de Empleo Provisional]", second_id) + '</tbody></table>'
        fetched = []

        def fetch(request):
            fetched.append(request.full_url)
            return first if len(fetched) == 1 else second

        result = read_board("https://belmontedemiranda.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertIn("Plan de Empleo", result.anuncios[0]["titulo"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(fetched), 2)


if __name__ == "__main__":
    unittest.main()
