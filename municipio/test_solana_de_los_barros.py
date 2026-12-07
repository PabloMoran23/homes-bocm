from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.solana_de_los_barros import read_municipal_archive
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, published: str) -> str:
    return f"""<tr class="class_name">
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procedimiento de prueba</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción pública</td>
      <td class="class_dateFrom">{published}</td>
    </tr>"""


class GestionaPaginationTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notices(self) -> None:
        board_url = "https://example.sedelectronica.es/board/"
        first = f"""<table>{_row(
            "11111111-1111-4111-8111-111111111111",
            "Anuncio de convocatoria de empleo",
            "Empleo público",
            "04/12/2026",
        )}</table>
        <div class="more_results" id="id1c"><button onclick="wicketAjaxGet('../?page=2')">Mostrar más</button></div>"""
        second = f"""<ajax-response><component id="id11"><![CDATA[<table>{_row(
            "22222222-2222-4222-8222-222222222222",
            "Anuncio de actividad cultural",
            "Otros",
            "05/12/2026",
        )}</table>]]></component><component id="id1c"><![CDATA[<div id="id1c" style="display:none;"></div>]]></component></ajax-response>"""
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return first if len(requests) == 1 else second

        result = read_board(board_url, delay_s=0, fetch=fetch, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([item["titulo"] for item in result.anuncios], [
            "Anuncio de convocatoria de empleo",
            "Anuncio de actividad cultural",
        ])
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo público")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-04")

    def test_reads_municipal_archive_pages_and_retains_non_urbanism_post(self) -> None:
        first_url = "https://solanadelosbarros.com/categoria/tablon-de-anuncios/"
        second_url = first_url + "page/2/"
        first = '''<div data-pages="2"><article id="post-101" class="post">
          <h2 class="entry-title"><a href="/anuncio-empleo/">Convocatoria de empleo</a></h2>
          <span class="updated rich-snippet-hidden">2026-12-04T10:00:00+01:00</span>
          <a rel="category tag">Empleo</a>
          <div class="fusion-post-content-container"><p>Convocatoria pública.</p></div>
        </article><a class="next page-numbers" href="/categoria/tablon-de-anuncios/page/2/">Siguiente</a></div>'''
        second = '''<div data-pages="2"><article id="post-102" class="post">
          <h2 class="entry-title"><a href="/aviso-cultural/">Aviso de actividad cultural</a></h2>
          <a rel="category tag">Otros</a>
        </article></div>'''
        visited: list[str] = []

        def fetch(url: str) -> str:
            visited.append(url)
            return first if url == first_url else second

        result = read_municipal_archive(first_url, fetch=fetch)

        self.assertEqual(visited, [first_url, second_url])
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(result.anuncios[1]["titulo"], "Aviso de actividad cultural")


if __name__ == "__main__":
    unittest.main()
