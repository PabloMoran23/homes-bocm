"""Deterministic tests for Villafufre's municipal adapter."""
import unittest

from municipio.adapters.villafufre import VillafufreAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://villafufre.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">1/2026</td><td class="class_folderName">Procedimiento Genérico</td>
    <td class="class_boardCategory">Bandos</td><td class="class_description">Aviso público</td>
    <td class="class_dateFrom">01/12/2026</td></tr>'''


class VillafufreAdapterTests(unittest.TestCase):
    def test_adapter_points_to_gestiona_reader(self):
        adapter = VillafufreAyuntamientoAdapter("villafufre")
        self.assertEqual(adapter.BOARD_URL, "https://villafufre.sedelectronica.es/board/")

    def test_shared_reader_keeps_non_urbanism_notice_fields(self):
        doc_id = "8186ac7e-0468-40cd-a8b0-50c450efc001"
        page = """<html><table><tbody>""" + _row(doc_id, "BECAS 2026/2027") + "</tbody></table></html>"
        result = read_board(VillafufreAyuntamientoAdapter.BOARD_URL, fetch=lambda request: page,
                            sleep=lambda _: None)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "BECAS 2026/2027")
        self.assertEqual(notice["categoria"], "Bandos")
        self.assertEqual(notice["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-01")
        self.assertTrue(notice["url"].startswith("https://"))

    def test_shared_reader_follows_multiple_pages(self):
        board = VillafufreAyuntamientoAdapter.BOARD_URL
        first = ("<html><table><tbody>" + _row("8186ac7e-0468-40cd-a8b0-50c450efc001", "BECAS") +
                 "</tbody></table><a id=\"pager\" class=\"more_results\" href=\"/next\" "
                 "onclick=\"wicketAjaxGet('/next',null,null)\">Mostrar más</a></html>")
        second = ("<ajax-response>" + _row("7c5b4d4b-afd4-4b7e-9921-a19814cd5eb3", "BANDO") +
                  "<a id=\"pager\" class=\"more_results\" href=\"/last\" "
                  "onclick=\"wicketAjaxGet('/last',null,null)\">Mostrar más</a></ajax-response>")
        third = ('<ajax-response><component id="pager">'
                 '<![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>')
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return (first, second, third)[len(calls) - 1]

        result = read_board(board, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 3)
        self.assertEqual(result.clicks, 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
