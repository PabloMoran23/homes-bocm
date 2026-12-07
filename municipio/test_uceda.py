"""Deterministic regression checks for the Uceda Gestiona notice board."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.adapters.uceda import ACTUALIDAD_URL, _deduplicate, read_actualidad
from municipio.gestiona_board import read_board


BOARD = "https://uceda.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-{doc_id[:4]}</td>
      <td class="class_folderName">Publicación municipal</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción</td>
      <td class="class_dateFrom">05/12/2026</td>
    </tr>'''


def _more(endpoint: str) -> str:
    return f'''<a class="more_results" href="#" onclick="wicketAjaxGet('{endpoint}', function() {{}});">Mostrar más</a>'''


class UcedaGestionaReaderTests(unittest.TestCase):
    def test_deduplicates_an_official_post_mirrored_on_the_board(self) -> None:
        rows = _deduplicate([
            {"id": "gestiona-1", "titulo": "Convocatoria de empleo", "fecha_publicacion": "2026-12-03", "url": "https://uceda.sedelectronica.es/preview-document/1"},
            {"id": "uceda-web-1", "titulo": "Convocatoria de empleo", "fecha_publicacion": "2026-12-03", "url": "https://aytouceda.es/convocatoria-empleo/", "descripcion": "Bases municipales"},
        ])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "gestiona-1")
        self.assertEqual(rows[0]["urls_fuente"], ["https://uceda.sedelectronica.es/preview-document/1", "https://aytouceda.es/convocatoria-empleo/"])
        self.assertEqual(rows[0]["descripcion"], "Bases municipales")

    def test_reads_all_pages_and_keeps_non_urbanism_notices(self) -> None:
        pages = [
            "<table>" + _row("11111111-1111-1111-1111-111111111111", "Convocatoria de empleo temporal", "Empleo") + "</table>" + _more("/board/more?page=1"),
            "<table>" + _row("22222222-2222-2222-2222-222222222222", "Aprobación de ordenanza", "Normativa") + "</table>" + _more("/board/more?page=2"),
            "<table>" + _row("33333333-3333-3333-3333-333333333333", "Aviso de corte de agua", "Avisos") + "</table>",
        ]
        requests: list[urllib.request.Request] = []

        def fetch(request: urllib.request.Request) -> str:
            requests.append(request)
            return pages[len(requests) - 1]

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)

        self.assertEqual(len(requests), 3)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(
            [row["titulo"] for row in result.anuncios],
            ["Convocatoria de empleo temporal", "Aprobación de ordenanza", "Aviso de corte de agua"],
        )
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-05")

    def test_reads_all_actualidad_pages_and_detail_attachments(self) -> None:
        page_one = '''<article class="category-empleo">
          <h3 class="elementor-post__title"><a href="https://aytouceda.es/empleo-2026/">Bases de empleo temporal</a></h3>
          <span class="elementor-post-date">03/12/2026</span>
          <div class="elementor-post__excerpt">Convocatoria de empleo</div>
        </article>
        <nav class="pagination"><a href="https://aytouceda.es/actualidad/page/2/">Siguiente »</a></nav>'''
        page_two = '''<article class="category-actualidad">
          <h3 class="elementor-post__title"><a href="https://aytouceda.es/aviso-agua/">Aviso de corte de agua</a></h3>
          <span class="elementor-post-date">04/12/2026</span>
        </article>'''
        details = {
            "https://aytouceda.es/empleo-2026/": '''<div class="elementor-widget-theme-post-content"><p>Publicación de bases.</p><a href="/wp-content/uploads/bases.pdf">DESCARGAR DOCUMENTO</a></div><time datetime="2026-12-03T10:00:00+00:00"></time>''',
            "https://aytouceda.es/aviso-agua/": '''<div class="elementor-widget-theme-post-content"><p>Interrupción temporal del suministro.</p></div>''',
        }
        pages = {ACTUALIDAD_URL: page_one, "https://aytouceda.es/actualidad/page/2/": page_two, **details}
        requested: list[str] = []

        def fetch(url: str) -> str:
            requested.append(url)
            return pages[url]

        rows, archive_pages, detail_pages, truncated = read_actualidad(fetch=fetch)

        self.assertEqual(archive_pages, 2)
        self.assertEqual(detail_pages, 2)
        self.assertEqual(len(requested), 4)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 2)
        employment = next(row for row in rows if row["titulo"] == "Bases de empleo temporal")
        self.assertEqual(employment["fecha_publicacion"], "2026-12-03")
        self.assertEqual(employment["categoria"], "empleo")
        self.assertEqual(employment["adjuntos"][0]["url"], "https://aytouceda.es/wp-content/uploads/bases.pdf")


if __name__ == "__main__":
    unittest.main()
