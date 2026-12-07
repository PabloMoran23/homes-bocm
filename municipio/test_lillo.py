import unittest

from municipio.adapters.lillo import parse_avisos_page, parse_planning
from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://aytodelillo.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción original</td>
      <td class="class_dateFrom">06/12/2026</td>
    </tr>'''


class LilloAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        page = _row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Empleo Público")
        rows = parse_rows(page, "https://aytodelillo.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Empleo Público")
        self.assertEqual(rows[0]["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-06")
        self.assertEqual(rows[0]["url"], "https://aytodelillo.sedelectronica.es/preview-document/00000000-0000-0000-0000-000000000001")

    def test_shared_gestio_reader_follows_multiple_pages(self):
        board = "https://aytodelillo.sedelectronica.es/board/"
        first_row = _row("00000000-0000-0000-0000-000000000001", "Primer anuncio")
        second_row = _row("00000000-0000-0000-0000-000000000002", "Segundo anuncio")
        first = f'''<table class="AdvertisementBoardListPanel"><tbody>{first_row}</tbody></table>
          <a class="more_results" onclick="wicketAjaxGet('/next')">Mostrar más</a>'''
        second = f'<ajax-response><component id="table">{second_row}</component></ajax-response>'
        pages = iter((first, second))
        result = read_board(board, fetch=lambda request: next(pages), delay_s=0)
        self.assertEqual([r["titulo"] for r in result.anuncios], ["Primer anuncio", "Segundo anuncio"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)

    def test_planning_inventory_emits_official_documents_without_dates(self):
        html = '''<h4><strong>Normas Subsidiarias de Lillo</strong></h4><table>
          <tr><td>Título</td><td>Fichero</td></tr>
          <tr><td>Índice</td><td><a href="https://aytodelillo.es/images/indice.pdf">Ver Fichero</a></td></tr>
          <tr><td>Plano 1</td><td><a href="https://aytodelillo.es/images/plano.pdf">Ver Fichero</a></td></tr>
        </table>'''
        rows = parse_planning(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Normas Subsidiarias de Lillo")
        self.assertEqual(rows[0]["fecha"], None)
        self.assertEqual(len(rows[0]["documentos"]), 2)

    def test_municipal_avisos_list_keeps_non_urbanism_and_pagination(self):
        page = '''<table><tr class="cat-list-row0"><td class="list-title">
          <a href="/ayuntamiento/avisos/empleo">Convocatoria de empleo</a></td>
          <td class="list-date">06 Marzo 2025</td></tr></table>
          <a rel="next" href="?start=1">Siguiente</a>'''
        rows, next_url = parse_avisos_page(page)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-03-06")
        self.assertEqual(rows[0]["url"], "https://www.aytodelillo.es/ayuntamiento/avisos/empleo")
        self.assertEqual(next_url, "https://www.aytodelillo.es/ayuntamiento/avisos?start=1")


if __name__ == "__main__":
    unittest.main()
