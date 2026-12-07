"""Deterministic checks for Hinojos' shared Gestiona notice board setup."""
import unittest

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">42/2026</td><td class="class_folderName">Procedimiento Genérico</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">{date}</td></tr>'''


def _more(path: str) -> str:
    return f'''<a id="pager" class="more_results" onclick="wicketAjaxGet('{path}',null,null)">Mostrar más</a>'''


class HinojosBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notices(self):
        first = '<table>' + _row("11111111-1111-1111-1111-111111111111", "Bases bolsa empleo", "Empleo Público", "04/12/2026") + '</table>' + _more("/next-2")
        page_two = (
            '<ajax-response><component id="rows"><![CDATA['
            + _row("22222222-2222-2222-2222-222222222222", "Ordenanza deportiva", "Ordenanzas y reglamentos", "03/12/2026")
            + ']]></component><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>'
        )
        responses = {"https://hinojos.sedelectronica.es/board/": first,
                     "https://hinojos.sedelectronica.es/next-2": page_two}

        result = read_board(
            "https://hinojos.sedelectronica.es/board/",
            fetch=lambda request: responses[request.full_url], sleep=lambda _: None,
        )

        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo Público")
        self.assertEqual(result.anuncios[1]["titulo"], "Ordenanza deportiva")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-12-03")
        self.assertTrue(all(row["url"].startswith("https://hinojos.sedelectronica.es/preview-document/")
                            for row in result.anuncios))


if __name__ == "__main__":
    unittest.main()
