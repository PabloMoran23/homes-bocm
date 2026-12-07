"""Deterministic tests for Chimeneas source parsing and Gestiona pagination."""
import unittest
from unittest.mock import patch

from municipio.adapters.chimeneas import ChimeneasAyuntamientoAdapter, parse_planning_documents
from municipio.gestiona_board import BoardResult, read_board


def _row(doc_id: str, title: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Avisos generales</td>
    <td class="class_boardCategory">Anuncios</td><td class="class_description">Aviso municipal</td>
    <td class="class_dateFrom">06/12/2026</td>
    <td><a href="/preview-document/{doc_id}">ver</a></td></tr>'''


def _more(path: str) -> str:
    return f'<div><a id="pager" class="more_results" onclick="wicketAjaxGet(\'{path}\')">Más</a></div>'


class ChimeneasAdapterTests(unittest.TestCase):
    def test_planning_inventory_has_stable_official_document_records(self):
        html = '''<a href="/export/sites/Chimeneas/.galleries/Plan-de-Ordenacion-Urbana-Documentos/NN.SS.-Chimeneas.pdf">NN.SS.-Chimeneas</a>
        <a href="https://example.org/other.pdf">Ignore</a>'''
        rows = parse_planning_documents(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "NN.SS.-Chimeneas")
        self.assertEqual(rows[0]["url"], "https://www.chimeneas.es/export/sites/Chimeneas/.galleries/Plan-de-Ordenacion-Urbana-Documentos/NN.SS.-Chimeneas.pdf")
        self.assertIsNone(rows[0]["fecha_publicacion"])

    @patch("municipio.adapters.chimeneas.requests.get")
    @patch("municipio.adapters.chimeneas.read_board")
    def test_archive_adds_older_non_duplicate_notice(self, mock_board, mock_get):
        class Response:
            def __init__(self, url, text):
                self.url, self.text = url, text
            def raise_for_status(self):
                pass

        mock_board.return_value = BoardResult("https://chimeneas.sedelectronica.es/board/", [], 0, False)
        mock_get.side_effect = [
            Response("https://www.chimeneas.es/participacion/anuncios/", '<a href="/participacion/anuncios/old/">Cobranza 01/2026</a>'),
            Response("https://www.chimeneas.es/participacion/anuncios/old/", '''<div class="formatter noticia"><h1 class="tituloCabecera">Anuncio de cobranza</h1><p>miércoles 29 de abril 2026</p><a href="/docs/notice.pdf">Anuncio de cobranza 01_2026</a></div>'''),
        ]
        rows = ChimeneasAyuntamientoAdapter("chimeneas").read_anuncios("https://chimeneas.sedelectronica.es/board/").anuncios
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-04-29")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://www.chimeneas.es/docs/notice.pdf")

    @patch("municipio.adapters.chimeneas.requests.get")
    @patch("municipio.adapters.chimeneas.read_board")
    def test_archive_duplicate_is_deduplicated_by_matching_board_attachment(self, mock_board, mock_get):
        class Response:
            def __init__(self, url, text):
                self.url, self.text = url, text
            def raise_for_status(self):
                pass

        row = {"id": "gestiona-1", "titulo": "Anuncio convocatoria Juez de Paz sustituto"}
        mock_board.return_value = BoardResult("https://chimeneas.sedelectronica.es/board/", [row], 0, False)
        mock_get.side_effect = [
            Response("https://www.chimeneas.es/participacion/anuncios/", '<a href="/participacion/anuncios/call/">Juez de Paz</a>'),
            Response("https://www.chimeneas.es/participacion/anuncios/call/", '''<div class="formatter noticia"><h1 class="tituloCabecera">Convocatoria pública Juez de Paz</h1><p>lunes 23 de noviembre 2026</p><a href="/pdflink/notice.pdf">Descargar en PDF</a><a href="/export/Anuncio.pdf">Anuncio convocatoria Juez de Paz sustituto</a></div>'''),
        ]
        rows = ChimeneasAyuntamientoAdapter("chimeneas").read_anuncios("https://chimeneas.sedelectronica.es/board/").anuncios
        self.assertEqual(rows, [row])

    def test_non_urbanism_notice_is_kept_across_all_board_pages(self):
        first = '<table>' + _row("11111111-1111-4111-8111-111111111111", "Campaña de vacunación") + '</table>' + _more("/page2")
        second = '<table>' + _row("22222222-2222-4222-8222-222222222222", "Calendario de fiestas locales") + '</table>' + _more("/page3")
        final = '<ajax-response><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>'
        pages = [first, second, final]

        def fetch(_request):
            return pages.pop(0)

        result = read_board("https://chimeneas.sedelectronica.es/board/", fetch=fetch, sleep=lambda _delay: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["titulo"], "Campaña de vacunación")
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-06")


if __name__ == "__main__":
    unittest.main()
