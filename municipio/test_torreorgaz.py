import unittest

from municipio.adapters.torreorgaz import parse_planning_inventory
from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, date: str, url: str = "https://torreorgaz.sedelectronica.es/board/") -> str:
        return (f'<tr><td class="class_name"><a href="/preview-document/{doc_id}"></a>{title}</td>'
            f'<td class="class_dateFrom">{date}</td></tr>')


class TorreorgazAdapterTests(unittest.TestCase):
    def test_planning_inventory_keeps_official_date_and_record_identity(self):
        source = """<div>
        <a class='unenlaceafiguradeplaneamiento' title='Modificación municipal - (fecha publicación A.D. : 29/01/2026)'
          onclick=\"addTab('/SITEX/ptofiguras/viewsigcat/40580','Torreorgaz - M-001')\">M-001 - V</a>
        <a class='unenlaceafiguradeplaneamiento' title='Expediente sin fecha'
          onclick=\"addTab('/SITEX/ptofiguras/viewsigcat/41236','Torreorgaz - M-002')\">M-002 - TR</a>
        </div>"""
        rows = parse_planning_inventory(source)
        self.assertEqual([r["id"] for r in rows], ["torreorgaz-sitex-40580", "torreorgaz-sitex-41236"])
        self.assertEqual(rows[0]["titulo"], "Modificación municipal")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-01-29")
        self.assertIsNone(rows[1]["fecha_publicacion"])

    def test_non_urbanism_notice_is_parsed(self):
        html = _row("09846e6b-259d-405c-9a39-83158d49f45b", "LISTADO DEFINITIVO DIRECTOR CONCILIA NAVIDAD 2026", "01/12/2026")
        rows = parse_rows(html, "https://torreorgaz.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertIn("CONCILIA", rows[0]["titulo"])
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-01")

    def test_shared_reader_follows_multiple_pages(self):
        board = "https://example.test/board/"
        first = (_row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "01/12/2026") +
                 '<a id="pager" class="more_results" href="#" onclick="wicketAjaxGet(\'/next1\')">Más</a>')
        second = (_row("00000000-0000-0000-0000-000000000002", "Aprobación de ordenanza", "02/12/2026") +
                  '<a id="pager2" class="more_results" href="#" onclick="wicketAjaxGet(\'/next2\')">Más</a>')
        final = _row("00000000-0000-0000-0000-000000000003", "Adjudicación de contrato", "03/12/2026")
        responses = iter([first, f'<ajax-response><component id="pager"><![CDATA[{second}]]></component></ajax-response>',
                          f'<ajax-response><component id="pager2"><![CDATA[{final}]]></component>'
                          '<component id="pager2"><![CDATA[<div id="pager2" style="display:none"></div>]]></component></ajax-response>'])
        result = read_board(board, fetch=lambda request: next(responses), delay_s=0)
        self.assertEqual(result.clicks, 2)
        self.assertEqual(len(result.anuncios), 3)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
