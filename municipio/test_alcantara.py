"""Deterministic tests for Alcántara's shared Gestiona notice configuration."""

from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import read_board
from municipio.adapters.alcantara import parse_planning_inventory


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="https://alcantara.sedelectronica.es/preview-document/{doc_id}">{title}</a>'
        '</td><td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_dateFrom">06/12/2026</td></tr>'
    )


class AlcantaraBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_paginates(self) -> None:
        first = (
            '<table>' + _row("00000000-0000-0000-0000-000000000001", "Ayuda escolar")
            + '</table><a class="more_results" id="pager">'
            + "<script>wicketAjaxGet('/board/more?page=1')</script></a>"
        )
        second = (
            '<ajax-response><component id="rows"><![CDATA['
            + _row("00000000-0000-0000-0000-000000000002", "Ayuda transporte")
            + "]]></component></ajax-response>"
        )
        pages = [first, second]
        requests: list[str] = []

        def fetch(request: urllib.request.Request) -> str:
            requests.append(request.full_url)
            return pages.pop(0)

        result = read_board(
            "https://alcantara.sedelectronica.es/board/",
            delay_s=0,
            fetch=fetch,
            sleep=lambda _: None,
        )

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Ayuda escolar", "Ayuda transporte"])
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-06")
        self.assertTrue(result.anuncios[0]["url"].startswith("https://"))

    def test_planning_inventory_keeps_source_date_and_status(self) -> None:
        page = (
            "<ul><li><a id='identificadordelenlaceaplaneamiento40210' "
            "class='unenlaceafiguradeplaneamiento' title='Modificación puntual nº 9 "
            "(fecha publicación A.D. : 28/11/2025)' "
            "onclick=\"addTab('/SITEX/ptofiguras/viewsigcat/40210','Alcántara - M-009');\">"
            "<img title='En trámite' alt='En trámite'/>M-009 - TR</a></li></ul>"
        )
        [record] = parse_planning_inventory(page)
        self.assertEqual(record["id"], "alcantara-sitex-40210")
        self.assertEqual(record["fecha_publicacion"], "2025-11-28")
        self.assertEqual(record["fase"], "En trámite")
        self.assertEqual(record["codigo_instrumento"], "M-009 - TR")


if __name__ == "__main__":
    unittest.main()
