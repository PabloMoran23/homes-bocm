from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.montillana import BOARD_URL, MontillanaAyuntamientoAdapter, _municipal_rows
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://montillana.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">{category}</td><td class="class_description">{title}</td>
      <td class="class_dateFrom">06/12/2026</td>
    </tr>'''


class MontillanaNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata(self):
        page = _row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo público")
        from municipio.gestiona_board import parse_rows
        rows = parse_rows(page, BOARD_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-06")
        self.assertIn("preview-document", rows[0]["url"])

    def test_reader_visits_multiple_pages_and_deduplicates(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        marker = "../?page-token=2"
        first = (_row(first_id, "Convocatoria de empleo público") +
                 f'<a class="more_results" href="{marker}" onclick="wicketAjaxGet(\'{marker}\')">Mostrar más</a>')
        second = _row(second_id, "Aprobación de presupuesto")
        visited: list[str] = []

        def fetch(request: Request) -> str:
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board(BOARD_URL, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(visited), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {first_id, second_id})

    def test_board_contract_and_stable_plan_identity(self):
        adapter = MontillanaAyuntamientoAdapter("montillana")
        self.assertEqual(adapter.read_anuncios.__annotations__["return"], "BoardResult")
        rows1 = adapter.planning_rows()
        rows2 = adapter.planning_rows()
        self.assertEqual(rows1, rows2)
        self.assertEqual(rows1[0]["codigo_ine"], "18137")
        self.assertEqual(rows1[0]["fecha_publicacion"], "2015-01-28")

    def test_municipal_notices_list_retains_house_announcement(self):
        page = '''<input class="totalPages" value="1" />
          <li class="elementoListado pagina_1" data-tipo="AnuncioAlhambra"><div class="contenido_elemento">
          <a class="enlace_elemento" href="/participacion/anuncios/VIVIENDA-EN-VENTA/" title="Vivienda en venta">Ir al detalle</a>
          <div class="metas_elemento"><div class="fecha_elemento">11 julio 2025</div></div>
          <h3 class="titulo_elemento">Vivienda en venta</h3></div></li>'''
        rows, pages = _municipal_rows(page, "https://www.montillana.es/participacion/anuncios/")
        self.assertEqual(pages, 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-07-11")
        self.assertEqual(rows[0]["url"], "https://www.montillana.es/participacion/anuncios/VIVIENDA-EN-VENTA/")
        self.assertEqual(rows[0]["categoria"], "Anuncios")

    def test_municipal_news_widget_is_not_mixed_into_notices_list(self):
        page = '''<li class="elementoListado pagina_1" data-tipo="NoticiaAlhambra">
          <a class="enlace_elemento" href="/municipio/noticias/noticia/" title="Noticia">Noticia</a></li>'''
        rows, _ = _municipal_rows(page, "https://www.montillana.es/participacion/anuncios/")
        self.assertEqual(rows, [])


if __name__ == "__main__":
    unittest.main()
