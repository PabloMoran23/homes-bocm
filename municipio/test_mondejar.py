import unittest

from municipio.gestiona_board import parse_rows, read_board
from municipio.adapters.mondejar import parse_documents


def row(doc_id, title, date):
    return f'''<tr><td class="class_name">{title}<a href="https://mondejar.sedelectronica.es/preview-document/{doc_id}">document</a></td>
    <td class="class_dateFrom">{date}</td><td class="class_folderCode">{doc_id[:8]}</td></tr>'''


class MondejarParserTests(unittest.TestCase):
    def test_notice_parser_preserves_non_urbanism_notice_and_date(self):
        document_id = "a2ea57c7-3727-4b8e-aaaf-2dad9f4a9969"
        page = '<table>' + row(document_id, "ANUNCIO DE ACTO PÚBLICO DE APERTURA DE PROPOSICIONES", "04/12/2026") + '</table>'
        records = parse_rows(page, "https://mondejar.sedelectronica.es/board/")
        self.assertEqual(len(records), 1)
        self.assertIn("ANUNCIO DE ACTO PÚBLICO", records[0]["titulo"])
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-04")
        self.assertTrue(records[0]["url"].startswith("https://mondejar.sedelectronica.es/preview-document/"))

    def test_gestiona_reader_paginates_until_server_confirms_end(self):
        one = "a2ea57c7-3727-4b8e-aaaf-2dad9f4a9969"
        two = "8930da84-9c8e-41ac-bcf8-fef48864c029"
        three = "469035de-153a-488b-a5b5-780f547fb88f"
        first = f'''<table>{row(one, "ANUNCIO DE APERTURA", "04/12/2026")}</table>
        <div class="more_results" id="pager1"><a onclick="wicketAjaxGet('/next1')"></a></div>'''
        second = f'''<ajax-response><component id="record2"><![CDATA[{row(two, "Anuncio urbanístico", "13/11/2026")}]]></component>
        <component id="pager2"><![CDATA[<div class="more_results" id="pager2"><a onclick="wicketAjaxGet('/next2')"></a></div>]]></component></ajax-response>'''
        final = f'''<ajax-response><component id="record3"><![CDATA[{row(three, "20261103 Certificado pleno punto 6", "09/11/2026")}]]></component>
        <component id="pager2"><![CDATA[<div id="pager2" style="display:none"></div>]]></component></ajax-response>'''
        pages = {"https://mondejar.sedelectronica.es/board/": first,
                 "https://mondejar.sedelectronica.es/next1": second,
                 "https://mondejar.sedelectronica.es/next2": final}
        visited = []

        def fetch(request):
            visited.append(request.full_url)
            return pages[request.full_url]

        result = read_board("https://mondejar.sedelectronica.es/board/", fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(visited), 3)
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-11-13")

    def test_planning_document_parser_keeps_absolute_document_links(self):
        page = '''<a href="https://mondejar.sedelectronica.es/preview-document/18a746dc-27ce-4efd-8b27-ffe119e03be9">Catálogo de Bienes Protegidos</a>'''
        rows = parse_documents(page, "https://mondejar.sedelectronica.es/transparency/abc/", "CATÁLOGO")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Catálogo de Bienes Protegidos")
        self.assertEqual(rows[0]["url"], "https://mondejar.sedelectronica.es/preview-document/18a746dc-27ce-4efd-8b27-ffe119e03be9")


if __name__ == "__main__":
    unittest.main()
