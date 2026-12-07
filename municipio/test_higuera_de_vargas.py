"""Deterministic parser coverage for the official Gestiona notice board."""
import unittest

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_dateFrom">{date}</td>
    <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class HigueraDeVargasBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_all_pages(self):
        board = "https://higueradevargas.sedelectronica.es/board/"
        first = f'''<table>{_row("11111111-1111-4111-8111-111111111111", "Bases selección personal", "Empleo Público", "03/12/2026")}</table>
        <a class="more_results" id="pager" href="#" onclick="wicketAjaxGet('/board/more?page=1')">Mostrar más</a>'''
        second = f'''<ajax-response><component id="rows"><![CDATA[<table>{_row("22222222-2222-4222-8222-222222222222", "Anuncio padrón fiscal", "Anuncios", "02/12/2026")}</table>]]></component>
        <component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>'''
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(board, fetch=fetch, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo Público")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-03")
        self.assertEqual(result.anuncios[1]["categoria"], "Anuncios")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-12-02")


if __name__ == "__main__":
    unittest.main()
