"""Deterministic contract tests for Atzeneta's shared Gestiona reader."""
import unittest
from urllib.request import Request

from municipio.adapters.atzeneta_del_maestrat import AtzenetaDelMaestratAdapter
from municipio.gestiona_board import parse_rows, read_board
from municipio.adapters.atzeneta_del_maestrat import parse_bandos

BOARD = "https://atzenetadelmaestrat.sedelectronica.es/board/"
DOC1 = "11111111-1111-4111-8111-111111111111"
DOC2 = "22222222-2222-4222-8222-222222222222"


def row(doc, title):
    return (f'<tr><td class="class_name">{title}</td><td class="class_folderCode">EXP-1</td>'
            f'<td class="class_boardCategory">General</td><td class="class_description">Aviso público</td>'
            f'<td class="class_dateFrom">02/12/2026</td><td><a href="/preview-document/{doc}">Ver</a></td></tr>')


class AtzenetaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        parsed = parse_rows(row(DOC1, "Convocatoria de empleo público"), BOARD)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(parsed[0]["categoria"], "General")
        self.assertEqual(parsed[0]["fecha_publicacion"], "2026-12-02")
        self.assertTrue(parsed[0]["id"].startswith("gestiona-"))

    def test_reader_follows_more_and_unions_documents(self):
        page1 = row(DOC1, "Aviso municipal") + '<div id="pager1" class="more_results"><a wicketAjaxGet("/next?x=1")">Más</a></div>'
        page2 = '<ajax-response>' + row(DOC2, "Subvención municipal") + '<div id="pager2" class="more_results"><a wicketAjaxGet("/last?x=2")">Más</a></div></ajax-response>'
        page3 = '<ajax-response><component id="pager2"><![CDATA[<div id="pager2" style="display:none"></div>]]></component></ajax-response>'
        responses = [page1, page2, page3]
        def fetch(request: Request):
            return responses.pop(0)
        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Aviso municipal", "Subvención municipal"])
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)


    def test_bandos_list_and_attachment_are_included(self):
        listing = '<h2>Bandos</h2><a href="/es/bandos/aviso">Aviso agrícola</a>'
        article = ('<html><h1>Autorización de quemas</h1><time datetime="2026-10-01"></time>'
                   '<div class="field--name-body"><p>Información pública</p>'
                   '<a href="/files/aviso.pdf">Documento PDF</a></div></html>')
        rows, pages, truncated = parse_bandos(listing, fetch=lambda url: article)
        self.assertEqual(pages, 2)
        self.assertFalse(truncated)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-10-01")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://www.atzenetadelmaestrat.es/files/aviso.pdf")

    def test_adapter_delegates_to_shared_reader(self):
        adapter = AtzenetaDelMaestratAdapter("atzeneta-del-maestrat")
        self.assertEqual(adapter.slug, "atzeneta-del-maestrat")
        self.assertTrue(callable(adapter.read_anuncios))


if __name__ == "__main__":
    unittest.main()
