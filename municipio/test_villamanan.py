import unittest

from municipio.adapters.villamanan import parse_archive, parse_employment, parse_planning
from municipio.gestiona_board import read_board


class VillamananParserTests(unittest.TestCase):
    def test_archive_includes_non_urbanism_and_explicit_dates(self):
        html = '''<div><a href="/_contenidos/tablon-de-anuncios/2020/empleo.html">Convocatoria de empleo</a>
        <p>Fecha de publicación: Fri Jun 19 00:00:00 CEST 2020</p></div>'''
        rows = parse_archive(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2020-06-19")
        self.assertTrue(rows[0]["url"].startswith("https://www.aytovillamanan.es/"))

    def test_planning_parser_captures_rows_and_catalog_dates(self):
        html = '''<p>Código INE: 24212</p><p>Listado de Documentos</p><table>
        <tr><th>Libro</th><th>Instrumento</th><th>Fecha de publicación</th><th>Fecha acuerdo</th><th>Título</th></tr>
        <tr><td>PU</td><td>NS</td><td>09/07/1991</td><td></td><td><a href="openDocuIndice.do?cDocId=123">Normas Subsidiarias</a></td></tr>
        <tr><td>PU</td><td>PP</td><td>18/05/2012</td><td>24/11/2011</td><td><a href="ldoc_files.do?cDocId=124">Plan Parcial Las Eras</a></td></tr>
        </table>'''
        rows = parse_planning(html)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["fecha_publicacion"], "1991-07-09")
        self.assertIsNone(rows[0]["fecha_acuerdo"])
        self.assertEqual(rows[1]["fecha_acuerdo"], "2011-11-24")

    def test_employment_list_preserves_attachment(self):
        html = '''<div class="basico"><h3>Selección de personal municipal</h3>
        <p>Bases para la selección.</p><a href="/bases.pdf">bases</a></div>'''
        rows = parse_employment(html)
        self.assertEqual(rows[0]["titulo"], "Selección de personal municipal")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://www.aytovillamanan.es/bases.pdf")

    def test_shared_gestio_reader_follows_more_and_keeps_non_urbanism_rows(self):
        def row(doc_id, title):
            return (f'<tr><td class="class_name">{title}</td><td class="class_folderCode">{doc_id}</td>'
                    f'<td><a href="https://villamanan.sedelectronica.es/preview-document/{doc_id}"></a></td></tr>')
        first = ('<div id="pager"><a class="more_results" onclick="wicketAjaxGet(\'/next\')">Más</a></div>'
                 + row("11111111-1111-1111-1111-111111111111", "Anuncio de empleo"))
        second = ('<ajax-response><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]>'
                  '</component><component id="rows"><![CDATA['
                  + row("22222222-2222-2222-2222-222222222222", "Bando festivo")
                  + ']]></component></ajax-response>')
        calls = []
        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second
        result = read_board("https://villamanan.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["titulo"], "Anuncio de empleo")


if __name__ == "__main__":
    unittest.main()
