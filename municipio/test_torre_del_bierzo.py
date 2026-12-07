from __future__ import annotations

import unittest

from municipio.adapters.torre_del_bierzo import TorreDelBierzoAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP/1</td><td class="class_folderName">Procedimiento general</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">01/02/2026</td></tr>'''


class TorreDelBierzoAdapterTests(unittest.TestCase):
    def test_planning_parser_preserves_records_without_inventing_dates(self):
        html = '''<table class="TransparencyListPanel"><tbody>
        <tr><td><a class="gIconLink exp">01. NUM - APROBACION INICIAL - EXPOSICION PUBLICA HASTA EL 28 DE OCTUBRE DE 2024<span>(76)</span></a></td></tr>
        <tr><td><a class="gIconLink exp">02. NUM. NUEVO PERIODO INFORMACION PUBLICA RELATIVA A 2ª APROBACION INICIAL DE LAS NORMAS URBANISTICAS MUNICIPALES. EXPOSICION PUBLICA HASTA EL 11 DICIEMBRE 2025</a></td></tr>
        </tbody></table>'''
        rows = TorreDelBierzoAyuntamientoAdapter.parse_planning(html)
        self.assertEqual(len(rows), 2)
        self.assertIn("2024", rows[0]["titulo"])
        self.assertIsNone(rows[0]["fecha_publicacion"])
        self.assertEqual(rows[0]["fecha_fin_exposicion"], "2024-10-28")
        self.assertEqual(rows[1]["fecha_fin_exposicion"], "2025-12-11")
        self.assertTrue(all(row["url_documento"].startswith("https://") for row in rows))

    def test_shared_board_reader_collects_non_urban_notice_across_pages(self):
        first = (
            '<table><tbody>' + _row("11111111-1111-4111-8111-111111111111", "BANDO TDT") +
            '</tbody></table><div class="more_results" id="pager"><a onclick="wicketAjaxGet(\'?x=next\')">Mostrar más</a></div>'
        )
        second = '<table><tbody>' + _row("22222222-2222-4222-8222-222222222222", "Presupuesto 2027", "Presupuesto") + '</tbody></table>'
        responses = iter((first, second))
        result = read_board(
            "https://torredelbierzo.sedelectronica.es/board/",
            fetch=lambda request: next(responses),
            sleep=lambda _: None,
        )
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["BANDO TDT", "Presupuesto 2027"])
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-02-01")


if __name__ == "__main__":
    unittest.main()
