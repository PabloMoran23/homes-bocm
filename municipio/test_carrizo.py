import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


def _page(row: str, more: bool) -> str:
    pager = '''<div class="more_results" id="pager">
      <button onclick="wicketAjaxGet('../?page=2')">Mostrar más</button>
    </div>''' if more else ""
    return f'<table class="AdvertisementBoardListPanel">{row}</table>{pager}'


class CarrizoBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notices(self):
        first = _page(_row("00000000-0000-0000-0000-000000000001", "Edicto de cobranza", "Anuncios", "25/09/2026"), True)
        final_fragment = _page(_row("00000000-0000-0000-0000-000000000002", "Bases de ayuda cultural", "Ayudas y Subvenciones", "12/08/2026"), False)
        last_response = ('<ajax-response><component id="pager"><![CDATA['
                         '<div id="pager" style="display:none"></div>'
                         ']]></component></ajax-response>')
        calls: list[Request] = []

        def fetch(request: Request) -> str:
            calls.append(request)
            return first if len(calls) == 1 else final_fragment + last_response

        result = read_board("https://carrizodelaribera.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)

        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["titulo"], "Edicto de cobranza")
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-09-25")
        self.assertEqual(result.anuncios[1]["titulo"], "Bases de ayuda cultural")
        self.assertEqual(result.anuncios[1]["categoria"], "Ayudas y Subvenciones")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-08-12")


if __name__ == "__main__":
    unittest.main()
