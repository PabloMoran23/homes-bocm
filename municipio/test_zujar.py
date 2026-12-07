"""Deterministic tests for Zújar's shared Gestiona board capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


_BOARD = '''<!doctype html><html><body>
<div class="advertisementBoardListPanel">
<table><tbody>
<tr><td class="class_name">Anuncio de empleo temporal</td>
<td class="class_folderCode">12/2026</td><td class="class_folderName">Empleo público</td>
<td class="class_boardCategory">Anuncios</td><td class="class_description">Lista provisional</td>
<td class="class_dateFrom">05/12/2026</td>
<td><a href="https://test.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111">Ver</a></td></tr>
</tbody></table>
<a id="pager" class="more_results" href="#" onclick="wicketAjaxGet('/next-one')">Más publicaciones</a>
</div></body></html>'''

_PAGE_2 = '''<ajax-response><component id="rows"><![CDATA[
<tr><td class="class_name">Aprobación de ordenanza</td>
<td class="class_folderCode">13/2026</td><td class="class_folderName">Disposiciones Normativas</td>
<td class="class_boardCategory">Anuncios</td><td class="class_description">Exposición pública</td>
<td class="class_dateFrom">06/12/2026</td>
<td><a href="https://test.sedelectronica.es/preview-document/22222222-2222-4222-8222-222222222222">Ver</a></td></tr>
<a id="pager" class="more_results" href="#" onclick="wicketAjaxGet('/next-two')">Más publicaciones</a>
]]></component></ajax-response>'''

_PAGE_3 = '''<ajax-response><component id="rows"><![CDATA[
<tr><td class="class_name">Aviso de corte de agua</td>
<td class="class_folderCode">14/2026</td><td class="class_folderName">Servicios municipales</td>
<td class="class_boardCategory">Anuncios</td><td class="class_description">Aviso a la ciudadanía</td>
<td class="class_dateFrom">07/12/2026</td>
<td><a href="https://test.sedelectronica.es/preview-document/33333333-3333-4333-8333-333333333333">Ver</a></td></tr>
]]></component></ajax-response>'''


class ZujarBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notices(self) -> None:
        pages = {"https://test.sedelectronica.es/board/": _BOARD,
                 "https://test.sedelectronica.es/next-one": _PAGE_2,
                 "https://test.sedelectronica.es/next-two": _PAGE_3}
        requests: list[str] = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return pages[request.full_url]

        result = read_board("https://test.sedelectronica.es/board/", fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(requests, list(pages))
        self.assertEqual(result.anuncios[0]["procedimiento"], "Empleo público")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-05")
        self.assertEqual(result.anuncios[1]["titulo"], "Aprobación de ordenanza")
        self.assertEqual(result.anuncios[2]["descripcion"], "Aviso a la ciudadanía")
        self.assertTrue(all(row["url"].startswith("https://test.sedelectronica.es/preview-document/") for row in result.anuncios))


if __name__ == "__main__":
    unittest.main()
