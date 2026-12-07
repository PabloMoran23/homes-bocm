from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board
from municipio.adapters.begijar import PLANNING_URL, _ATTACHMENT, parse_current_plan


def _row(doc_id: str, title: str, category: str, description: str) -> str:
    return f'''
    <tr><td class="class_name"><a href="https://begijar.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">{doc_id[:3]}/2026</td>
    <td class="class_folderName">Procedimiento genérico</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">{description}</td>
    <td class="class_dateFrom">04/12/2026</td></tr>'''


class BegijarTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = _row(
            "11111111-1111-1111-1111-111111111111",
            "Convocatoria de sesión extraordinaria",
            "Órganos de gobierno",
            "Convocatoria sesión extraordinaria y urgente",
        )
        from municipio.gestiona_board import parse_rows

        rows = parse_rows(html, "https://begijar.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de sesión extraordinaria")
        self.assertEqual(rows[0]["categoria"], "Órganos de gobierno")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertTrue(rows[0]["url"].startswith("https://"))

    def test_shared_reader_follows_pagination(self):
        board = "https://begijar.sedelectronica.es/board/"
        first = (
            '<table><tbody>'
            + _row("11111111-1111-1111-1111-111111111111", "Aviso municipal", "Anuncios", "Texto")
            + '</tbody></table><a id="pager" class="more_results" '
            'href="/board/more" onclick="wicketAjaxGet(\'/board/more\')">Mostrar más</a>'
        )
        second = (
            '<ajax-response><component id="rows"><![CDATA['
            + _row("22222222-2222-2222-2222-222222222222", "Notificación de padrón", "Anuncios", "Texto")
            + "]]></component></ajax-response>"
        )
        seen: list[str] = []

        def fetch(request: Request) -> str:
            seen.append(request.full_url)
            return first if len(seen) == 1 else second

        result = read_board(board, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(seen, [board, "https://begijar.sedelectronica.es/board/more"])

    def test_official_planning_figure_is_explicit_and_stable(self):
        parsed = parse_current_plan(
            "MUNICIPIO: 014. BEGÍJAR\nNN.SS. (Revisión)      19/12/2002 14/01/2003"
        )
        self.assertEqual(parsed["codigo_ine"], "23014")
        self.assertEqual(parsed["fecha"], None)
        self.assertEqual(parsed["url"], PLANNING_URL)
        self.assertEqual(parsed["id"], parse_current_plan(
            "MUNICIPIO: 014. BEGÍJAR\nNN.SS. (Revisión)      19/12/2002 14/01/2003"
        )["id"])

    def test_attachment_link_is_read_from_official_preview(self):
        html = '<iframe src="/preview/pdf/official-file.pdf"></iframe>'
        self.assertEqual(_ATTACHMENT.findall(html), ["/preview/pdf/official-file.pdf"])


if __name__ == "__main__":
    unittest.main()
