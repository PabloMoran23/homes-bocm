"""Deterministic parser and pagination checks for San Sadurniño's board."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board
from municipio.adapters.san_sadurnino import (
    parse_projects,
    parse_transparency_page,
    read_municipal_notices,
)


BOARD = "https://sansadurnino.sedelectronica.gal/board/"


def row(doc_id: str, title: str, date: str, category: str = "Anuncios") -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">9/2026</td>
      <td class="class_folderName">Procedemento Xenérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descrición {title}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class SanSadurninoBoardTests(unittest.TestCase):
    def test_transparency_archive_document_has_stable_global_id(self):
        page = '''<tr><td class="class_name"><a href="/preview-document/33333333-3333-4333-8333-333333333333"
          title="Resolución lista admitidas">Resolución lista admitidas</a></td></tr>'''
        rows = parse_transparency_page(
            page,
            "https://sansadurnino.sedelectronica.gal/transparency/archive/",
            ("Portal de Transparencia / Personal", "1.7.4. Anuncios selección"),
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "san-sadurnino-transparency-33333333-3333-4333-8333-333333333333")
        self.assertEqual(rows[0]["url"], "https://sansadurnino.sedelectronica.gal/preview-document/33333333-3333-4333-8333-333333333333")

    def test_municipal_avisos_archive_pagination_preserves_date_and_url(self):
        first_url = "https://sansadurnino.gal/category/avisos/"
        first = '''<article class="post-123 post category-avisos"><time datetime="2026-11-24T15:20:30+01:00">24 Novembro</time>
          <h2><a href="https://sansadurnino.gal/aviso-1/" title="Aviso 1">Aviso 1</a></h2>
          <div class="excerpt"><p>Resumo público</p></div></article>
          <a class="next page-numbers" href="https://sansadurnino.gal/category/avisos/page/2/">Next</a>'''
        second = '''<article class="post-124 post category-avisos"><time datetime="2026-10-10T09:00:00+02:00">10 Outubro</time>
          <h2><a href="https://sansadurnino.gal/aviso-2/">Aviso 2</a></h2></article>'''
        pages = {first_url: first, "https://sansadurnino.gal/category/avisos/page/2/": second}
        visited = []

        def fetch(url):
            visited.append(url)
            return pages[url]

        rows, page_count, truncated = read_municipal_notices(fetch=fetch)
        self.assertEqual(page_count, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(visited), 2)
        self.assertEqual([row["fecha_publicacion"] for row in rows], ["2026-11-24", "2026-10-10"])
        self.assertEqual(rows[0]["categoria"], "Avisos")
        self.assertEqual(rows[0]["descripcion"], "Resumo público")
        self.assertEqual(rows[1]["url"], "https://sansadurnino.gal/aviso-2/")

    def test_planning_record_uses_explicit_dates_and_official_documents(self):
        page = '''<h1>Planeamento urbanístico</h1>
          <p>O Pleno aprobou o 7 de novembro 2015 o documento inicial do Plan Xeral
          de Ordenación Municipal. O documento permaneceu en exposición pública até
          o 1 de febreiro de 2016, logo da publicación no DOG do 30 de novembro.
          O PXOM agarda aprobación provisional. Volven ser de aplicación as Normas
          Subsidiarias de Planeamento aprobadas o 23 de marzo de 1992.</p>
          <a href="https://www.xunta.es/dog/Publicados/2015/20151130/">DOG do 30 de novembro</a>
          <a href="https://siotuga.xunta.gal/siotuga/urb">SIOTUGA</a>
          <a href="https://siotuga.xunta.gal/siotuga/documents/nsp.pdf">NSP PDF</a>'''
        rows = parse_projects(page)
        self.assertEqual(len(rows), 2)
        nsp, project = rows
        self.assertEqual(nsp["fecha_acuerdo"], "1992-03-23")
        self.assertEqual(nsp["url_documento"], "https://siotuga.xunta.gal/siotuga/urb")
        self.assertEqual(nsp["documentos"], [{"url": "https://siotuga.xunta.gal/siotuga/documents/nsp.pdf"}])
        self.assertEqual(project["fecha_acuerdo"], "2015-11-07")
        self.assertEqual(project["fecha_publicacion"], "2015-11-30")
        self.assertEqual(project["fecha_fin_exposicion"], "2016-02-01")
        self.assertIsNone(project["lat"])
        self.assertEqual(project["url_documento"], "https://www.xunta.es/dog/Publicados/2015/20151130/")
        self.assertEqual(project["documentos"], [])

    def test_parser_keeps_non_urbanism_notice_and_source_metadata(self):
        page = row("11111111-1111-4111-8111-111111111111", "Edicto de exposición", "01/12/2026")
        records = parse_rows(page, BOARD)
        self.assertEqual(len(records), 1)
        notice = records[0]
        self.assertEqual(notice["titulo"], "Edicto de exposición")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["procedimiento"], "Procedemento Xenérico")
        self.assertEqual(notice["expediente"], "9/2026")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-01")
        self.assertEqual(notice["url"], "https://sansadurnino.sedelectronica.gal/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reader_visits_next_page_and_unions_all_notices(self):
        first = (
            '<table class="AdvertisementBoardListPanel">'
            + row("11111111-1111-4111-8111-111111111111", "Edicto", "01/12/2026")
            + "</table><a class=\"more_results\" onclick=\"wicketAjaxGet('../?next=1')\">Mostrar más</a>"
        )
        second = (
            '<table class="AdvertisementBoardListPanel">'
            + row("22222222-2222-4222-8222-222222222222", "Acta do Pleno", "23/11/2026", "Órganos de goberno")
            + "</table>"
        )
        visited: list[str] = []

        def fetch(request):
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(visited), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({notice["titulo"] for notice in result.anuncios}, {"Edicto", "Acta do Pleno"})


if __name__ == "__main__":
    unittest.main()
