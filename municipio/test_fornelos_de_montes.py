import json
import unittest
from urllib.request import Request

from municipio.adapters.fornelos_de_montes import parse_planning_records
from municipio.gestiona_board import read_board


def _row(document_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://fornelos.sedelectronica.gal/preview-document/{document_id}">{title}</a></td>
      <td class="class_folderCode">EXP/2026/7</td>
      <td class="class_folderName">Procedemento xenérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Publicación municipal para consulta pública</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


def _more(path: str) -> str:
    return f'<a class="more_results" onclick="wicketAjaxGet(\'{path}\')">Máis</a>'


class FornelosAdapterTests(unittest.TestCase):
    def test_planning_inventory_dates_and_stable_id(self):
        payload = json.dumps([{
            "id": "22830", "docnome": "PLAN XERAL DE ORDENACIÓN MUNICIPAL",
            "figura": "Plan Xeral de Ordenación Municipal", "idfigura": "151",
            "fechaaddef": "2003-06-27", "fechabop": "2003-09-23",
            "fechadog": "2003-09-12", "fechanormativabop": "2003-09-23",
        }])
        first = parse_planning_records(payload)
        second = parse_planning_records(payload)
        self.assertEqual(first, second)
        self.assertEqual(first[0]["codigo_ine"], "36019")
        self.assertEqual(first[0]["fecha_aprob"], "2003-06-27")
        self.assertEqual(first[0]["fecha_bop"], "2003-09-23")
        self.assertIsNone(first[0].get("lat"))

    def test_shared_reader_keeps_non_urban_notice_and_paginates(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        third_id = "33333333-3333-4333-8333-333333333333"
        pages = {
            "https://example.test/board/": _row(first_id, "Corte de auga", "Avisos", "01/12/2026") + _more("/more/2"),
            "https://example.test/more/2": _row(second_id, "Aprobación de ordenanza", "Normativa", "02/12/2026") + _more("/more/3"),
            "https://example.test/more/3": _row(third_id, "Lista de emprego", "Emprego", "03/12/2026"),
        }

        def fake_fetch(request: Request) -> str:
            return pages[request.full_url]

        result = read_board("https://example.test/board/", fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.anuncios[0]["titulo"], "Corte de auga")
        self.assertEqual(result.anuncios[0]["categoria"], "Avisos")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-01")
        self.assertEqual(result.anuncios[1]["procedimiento"], "Procedemento xenérico")


if __name__ == "__main__":
    unittest.main()
