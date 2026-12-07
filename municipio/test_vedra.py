from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.vedra import _read_pages, parse_detail, parse_listing


def listing(page: int, title: str, suffix: str) -> str:
    next_page = page + 1
    pagination = (
        '<div id="pagination"><a class="page-link" href="/board?page=1">1</a>'
        f'<a class="page-link" href="/board?page={next_page}">{next_page}</a></div>'
        if page == 1 else '<div id="pagination"><a class="page-link" href="/board?page=1">1</a></div>'
    )
    return f'''<html><h1>Taboleiro de anuncios</h1><form id="formBuscadorNoticias"></form>
      <div class="noticia top40"><h3><a href="/tablon/2025/{suffix}.html" title="Ver noticia">SERVIZOS SOCIAIS</a></h3>
      <p class="fecha">04/06/2025</p><p>{title}</p></div>{pagination}</html>'''


class VedraParserTests(unittest.TestCase):
    def test_listing_keeps_non_urbanism_notice_and_explicit_date(self):
        html = listing(1, "Convocatoria de emprego público", "ANUNCIO_1")
        rows, _ = parse_listing(html, "https://sede.vedra.es/board")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de emprego público")
        self.assertEqual(rows[0]["categoria"], "SERVIZOS SOCIAIS")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-06-04")

    def test_listing_pagination_reads_each_page_and_unions_rows(self):
        first_url = "https://sede.vedra.es/board"
        second_url = "https://sede.vedra.es/board?page=2"
        pages = {
            second_url: listing(2, "Aprobación de ordenanza", "ANUNCIO_2"),
        }
        visited: list[str] = []

        def fake_fetch(request: Request) -> str:
            visited.append(request.full_url)
            return pages[request.full_url]

        rows, page_count, truncated = _read_pages(
            first_url, listing(1, "Convocatoria de emprego", "ANUNCIO_1"), fake_fetch
        )
        self.assertEqual(page_count, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 2)
        self.assertEqual(visited, [second_url])
        self.assertEqual({row["titulo"] for row in rows}, {"Convocatoria de emprego", "Aprobación de ordenanza"})

    def test_detail_preserves_expediente_and_absolute_attachment(self):
        html = '''<p class="top40">Edicto municipal</p><div class="article">
          <contenidoCooficial><p>EXP: 2025/A001/000004</p></contenidoCooficial>
          <div class="listado-pag"><a title="bases.pdf" href="/docs/bases.pdf">bases.pdf</a></div>
          </div>'''
        detail = parse_detail(html, "https://sede.vedra.es/sxc/gl/notice.html")
        self.assertEqual(detail["expediente"], "2025/A001/000004")
        self.assertEqual(detail["adjuntos"][0]["url"], "https://sede.vedra.es/docs/bases.pdf")


if __name__ == "__main__":
    unittest.main()
