"""Deterministic tests for the Majadas adapter and its shared notice reader."""
import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board
from municipio.adapters.majadas import parse_planning_register


def _row(doc_id: str, title: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">General</td>
    <td class="class_boardCategory">Anuncios</td><td class="class_description">Aviso público</td>
    <td class="class_dateFrom">02/12/2026</td>
    <td><a href="/preview-document/{doc_id}">ver</a></td></tr>'''


class MajadasAdapterTests(unittest.TestCase):
    def test_planning_inventory_keeps_only_current_majadas_records(self):
        html = '''<table><tr><td>CC/1/2022</td><td>14/01/2022</td><td>PGM.M-002</td>
        <td>Majadas</td><td>Vigente</td><td><a href="/SITEX/planeamiento?ptofigura=40082">abrir</a></td></tr>
        <tr><td>CC/1/2008</td><td>14/02/2008</td><td>NNSS</td><td>Majadas</td>
        <td>No vigente</td><td><a href="/SITEX/planeamiento?ptofigura=31937">abrir</a></td></tr></table>'''
        rows = parse_planning_register(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_registro"], "2022-01-14")
        self.assertEqual(rows[0]["url"], "https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=40082")

    def test_non_urbanism_notice_and_second_board_page_are_captured(self):
        first = '<div id="pager"><table>' + _row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo") + '</table><a class="more_results" onclick="wicketAjaxGet(\'/ajax/1\')">Mostrar más</a></div>'
        second = '<div id="pager"><table>' + _row("00000000-0000-0000-0000-000000000002", "Anuncio de cobranza IAE") + '</table></div>'
        hidden = '<div id="pager" style="display:none"></div>'
        calls = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else (
                '<ajax-response><component id="rows">' + second.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") + '</component>'
                '<component id="pager">' + hidden.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") + '</component></ajax-response>')

        result = read_board("https://majadas.sedelectronica.es/board/", delay_s=0, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Convocatoria de empleo", "Anuncio de cobranza IAE"])
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-12-02")


if __name__ == "__main__":
    unittest.main()
