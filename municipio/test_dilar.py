import unittest
from unittest.mock import patch

from municipio.adapters.dilar import parse_archive, parse_archive_detail
from municipio.gestiona_board import parse_rows, read_board


class DilarAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_keeps_source_fields(self):
        page = '''<table><tr><td class="class_name">Anuncio de padrón de habitantes</td>
        <td class="class_folderCode">EXP-7</td><td class="class_folderName">Padrón Municipal</td>
        <td class="class_boardCategory">Anuncios</td><td class="class_description">Baja por inclusión indebida</td>
        <td class="class_dateFrom">01/11/2026</td><td><a href="/preview-document/12345678-1234-1234-1234-123456789012">PDF</a></td></tr></table>'''
        row = parse_rows(page, "https://dilar.sedelectronica.es/board/")[0]
        self.assertIn("padrón", row["titulo"].lower())
        self.assertEqual(row["categoria"], "Anuncios")
        self.assertEqual(row["procedimiento"], "Padrón Municipal")
        self.assertEqual(row["fecha_publicacion"], "2026-11-01")
        self.assertEqual(row["expediente"], "EXP-7")

    def test_official_archive_entries_dates_and_pagination_discovery(self):
        html = '''<div class="resultados_listado"><ul><li class="elementoListado">
        <div class="contenido_elemento"><a href="/participacion/anuncios/nombramiento/">Ir al detalle</a>
        <span>06 julio 2023</span><h3>Nombramiento de Tenientes de Alcalde</h3></div></li></ul>
        <a rel="next" href="?page=2">Siguiente</a></div>'''
        rows, next_pages = parse_archive(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2023-07-06")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(next_pages, ["https://www.dilar.es/participacion/anuncios/?page=2"])

    def test_archive_detail_retains_official_attachments(self):
        html = '''<a href="/pdflink/es/id/noticia.pdf">Descargar en PDF</a>
        <a href="https://dilar.sedelectronica.es/preview-document/12345678-1234-1234-1234-123456789012">ver PDF</a>
        <a href="https://example.invalid/out.pdf">external</a>'''
        attachments = parse_archive_detail(html, "https://www.dilar.es/participacion/anuncios/notice/")
        self.assertEqual(len(attachments), 2)
        self.assertTrue(all(x["url"].startswith("https://") for x in attachments))

    def test_gestiona_board_follows_multiple_pages(self):
        def row(doc_id, title):
            return (f'<tr><td class="class_name">{title}</td><td class="class_folderCode">1</td>'
                    f'<td class="class_folderName">General</td><td class="class_boardCategory">Anuncios</td>'
                    f'<td><a href="/preview-document/{doc_id}">doc</a></td></tr>')

        first = ("<table>" + row("11111111-1111-1111-1111-111111111111", "Primero") + "</table>"
                 '<div class="more_results" id="pager"><button onclick="wicketAjaxGet(\'/page2\')">Más</button></div>')
        second = ("<ajax-response>" + row("11111111-1111-1111-1111-111111111111", "Primero")
                  + row("22222222-2222-2222-2222-222222222222", "Segundo")
                  + '<component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>')
        requests = []

        def fetch(request):
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board("https://dilar.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(requests), 2)


if __name__ == "__main__":
    unittest.main()
