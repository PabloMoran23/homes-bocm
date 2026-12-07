from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{doc_id}">{title}</a></td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Publicación</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_description">Aviso municipal</td>'
        f'<td class="class_dateFrom">{date}</td></tr>'
    )


class EntrimoGestionaBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_ajax_second_page(self) -> None:
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = (
            '<table><tbody>'
            + _row(first_id, "BANDO DE CIERRE DO PARQUE", "Bandos", "07/04/2025")
            + '</tbody></table><div class="more_results" id="pager">'
            "<a href=\"#\" onclick=\"wicketAjaxGet('/next')\">Mostrar máis</a></div>"
        )
        second = (
            '<ajax-response><component id="rows"><![CDATA['
            + _row(second_id, "Acta de pleno", "Anuncios", "08/04/2025")
            + ']]></component><component id="pager"><![CDATA['
            '<div id="pager" style="display:none"></div>'
            ']]></component></ajax-response>'
        )
        requested: list[str] = []

        def fetch(request):
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(
            "https://entrimo.sedelectronica.es/board/",
            fetch=fetch,
            delay_s=0,
            sleep=lambda _: None,
        )

        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "BANDO DE CIERRE DO PARQUE")
        self.assertEqual(notice["categoria"], "Bandos")
        self.assertEqual(notice["fecha_publicacion"], "2025-04-07")
        self.assertEqual(notice["url"], f"https://entrimo.sedelectronica.es/preview-document/{first_id}")
        self.assertEqual(result.anuncios[1]["titulo"], "Acta de pleno")


if __name__ == "__main__":
    unittest.main()
