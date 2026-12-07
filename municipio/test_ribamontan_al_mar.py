import json
import tempfile
import unittest
from pathlib import Path

from municipio.adapters.ribamontan_al_mar import (
    INTERPRETATION_PDF,
    PLAN_DOCUMENTS,
    PLAN_PAGE,
    RibamontanAlMarAdapter,
    planning_record,
)
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class RibamontanAlMarTests(unittest.TestCase):
    def test_planning_record_uses_official_document_links_without_invented_dates(self):
        row = planning_record()
        self.assertEqual(row["url"], PLAN_PAGE)
        self.assertEqual(row["url_documento"], PLAN_DOCUMENTS)
        self.assertEqual(row["fecha"], None)
        self.assertEqual(row["documentos"][1]["url"], INTERPRETATION_PDF)

    def test_adapter_writes_plan_record(self):
        adapter = RibamontanAlMarAdapter("ribamontan-al-mar")
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "proyectos.jsonl"
            result = adapter.backfill_proyectos(output)
            rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(result["rows"], 1)
        self.assertEqual(rows[0]["codigo_ine"], "39061")

    def test_gestiona_reader_keeps_non_urbanism_notice_and_paginates(self):
        board = "https://ribamontanalmar.sedelectronica.es/board/"
        first = (
            '<table><tbody>' + _row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Empleo Público")
            + "</tbody></table><a class=\"more_results\" id=\"more\" onclick=\"wicketAjaxGet('/board/?wicket=ajax')\">Mostrar más</a>"
        )
        second_row = _row("00000000-0000-0000-0000-000000000002", "Aprobación de presupuesto", "Hacienda")
        escaped_row = second_row.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        response = (
            '<ajax-response><component id="more">&lt;div id="more" style="display:none"&gt;&lt;/div&gt;</component>'
            '<component id="table">&lt;table&gt;&lt;tbody&gt;' + escaped_row
            + '&lt;/tbody&gt;&lt;/table&gt;</component></ajax-response>'
        )
        responses = iter([first, response])
        result = read_board(board, fetch=lambda request: next(responses), delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo Público")
        self.assertIn("empleo", result.anuncios[0]["titulo"].lower())
        self.assertIn("Aprobación de presupuesto", [item["titulo"] for item in result.anuncios])


if __name__ == "__main__":
    unittest.main()
