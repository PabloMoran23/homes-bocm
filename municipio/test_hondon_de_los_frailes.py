"""Deterministic tests for the Hondón de los Frailes Gestiona board setup."""

import unittest
from unittest.mock import patch

from municipio.adapters.hondon_de_los_frailes import (
    HondonDeLosFrailesAdapter,
    parse_planning_page,
)
from municipio.gestiona_board import read_board


BOARD_URL = "https://hondondelosfrailes.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, procedure: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://hondondelosfrailes.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode">123/2026</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción de prueba</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class HondonDeLosFrailesAdapterTests(unittest.TestCase):
    def test_adapter_delegates_to_shared_reader(self):
        expected = object()
        with patch(
            "municipio.adapters.hondon_de_los_frailes.read_board",
            return_value=expected,
        ) as reader:
            adapter = HondonDeLosFrailesAdapter(
                slug="hondon-de-los-frailes",
                config={"request_delay_s": 0.0},
            )
            self.assertIs(adapter.read_anuncios(BOARD_URL), expected)
            reader.assert_called_once_with(BOARD_URL, delay_s=0.0)

    def test_reads_non_urbanism_notice_across_pages(self):
        first = (
            '<table class="AdvertisementBoardListPanel">'
            + _row(
                "00000000-0000-0000-0000-000000000001",
                "Nombramiento de funcionario interino",
                "Anuncios",
                "Nombramientos",
                "25/11/2026",
            )
            + "</table>"
            '<a class="more_results" href="#" '
            'onclick="wicketAjaxGet(\'../?page=2\')">Mostrar más</a>'
        )
        second = (
            '<ajax-response><component id="id11"><![CDATA['
            '<table class="AdvertisementBoardListPanel">'
            + _row(
                "00000000-0000-0000-0000-000000000002",
                "Aprobación inicial del presupuesto",
                "Presupuesto",
                "Elaboración y Aprobación del Presupuesto",
                "03/12/2026",
            )
            + "</table>]]></component></ajax-response>"
        )
        responses = iter((first, second))
        result = read_board(
            BOARD_URL,
            delay_s=0.0,
            fetch=lambda request: next(responses),
            sleep=lambda _: None,
        )

        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        employment = result.anuncios[0]
        self.assertEqual(employment["titulo"], "Nombramiento de funcionario interino")
        self.assertEqual(employment["categoria"], "Anuncios")
        self.assertEqual(employment["procedimiento"], "Nombramientos")
        self.assertEqual(employment["fecha_publicacion"], "2026-11-25")
        self.assertEqual(
            employment["url"],
            "https://hondondelosfrailes.sedelectronica.es/preview-document/"
            "00000000-0000-0000-0000-000000000001",
        )

    def test_extracts_the_official_current_planning_document(self):
        page = '''<h1>Plan General Estructural de Hondón de los Frailes (Versión Final)</h1>
          <a href="https://www.hondondelosfrailes.es/wp-content/uploads/2024/01/pge.pdf">
            D.O.G.V. Información pública versión final Plan General Estructural
          </a>
          <a href="https://www.hondondelosfrailes.es/wp-content/uploads/2024/01/planos.pdf">
            Planos de ordenación estructural
          </a>'''
        first = parse_planning_page(page)[0]
        second = parse_planning_page(page)[0]

        self.assertEqual(first["codigo_ine"], "03078")
        self.assertEqual(first["fecha_publicacion"], None)
        self.assertEqual(first["id"], second["id"])
        self.assertEqual(len(first["documentos"]), 2)
        self.assertEqual(first["documentos"][1]["titulo"], "Planos de ordenación estructural")


if __name__ == "__main__":
    unittest.main()
