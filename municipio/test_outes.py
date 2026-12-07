import unittest

from municipio.adapters.outes import (
    SEDE_BOARD,
    OutesAyuntamientoAdapter,
    parse_sede_rows,
    parse_website_board,
    read_sede_board,
)


def row(doc_id, title, category, date):
    return f'''<tr><td class="class_name"><a href="https://outes.sedelectronica.gal/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedemento xeral</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Aviso municipal</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class FakeResponse:
    def __init__(self, text, url):
        self.text = text
        self.url = url

    def raise_for_status(self):
        return None


class OutesAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = '''<table class="AdvertisementBoardListPanel"><tbody>''' + row(
            "doc-1", "Actividade cultural na Casa da Cultura", "Cultura e Deportes", "04/12/2026"
        ) + "</tbody></table>"
        records = parse_sede_rows(page)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["categoria"], "Cultura e Deportes")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-04")
        self.assertIn("doc-1", records[0]["url"])

    def test_wicket_pagination_reads_each_page(self):
        first = '''<table class="AdvertisementBoardListPanel"><tbody>''' + row(
            "first-id", "Aviso veciñal", "Anuncios", "03/12/2026"
        ) + '''</tbody></table><div class="more_results"><button onclick="wicketAjaxGet('../?page-token')">Máis</button></div>'''
        second = """<ajax-response>
          <component id="row2"><![CDATA[<tr>""" + row(
            "second-id", "Concerto municipal", "Cultura", "02/12/2026"
        ) + """</tr>]]></component>
          <component id="pager"><![CDATA[<div class="more_results" style="display:none"></div>]]></component>
        </ajax-response>"""
        visited = []

        def fake_get(url, **kwargs):
            visited.append(url)
            if url == SEDE_BOARD:
                return FakeResponse(first, url)
            return FakeResponse(second, url)

        result = read_sede_board(SEDE_BOARD, get=fake_get, delay_s=0)
        self.assertEqual(len(visited), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["titulo"], "Concerto municipal")

    def test_website_archive_keeps_general_notices_and_attachments(self):
        page = '''<section><div><h5><a href="/gl/anuncio/42-aviso">AVISO DE ACTIVIDADE CULTURAL</a></h5>
        <span>01/12/2026</span><p>Información pública para a veciñanza.</p>
        <p><a href="/uploads/aviso.pdf">Ver documento</a></p></div></section>'''
        rows = parse_website_board(page)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-01")
        self.assertEqual(rows[0]["descripcion"], "Información pública para a veciñanza.")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://www.outes.gal/uploads/aviso.pdf")

    def test_adapter_declares_expected_portal(self):
        adapter = OutesAyuntamientoAdapter("outes")
        self.assertEqual(adapter.base_url, "https://www.outes.gal")


if __name__ == "__main__":
    unittest.main()
