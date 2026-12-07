"""Deterministic tests for Vila-rodona's public board and POUM parsers."""
import unittest
from unittest.mock import patch

from municipio.adapters.vila_rodona import (
    BOARD_URL,
    POUM_PAGE,
    VilaRodonaAyuntamientoAdapter,
    parse_board_page,
    parse_poum_page,
    parse_preview_attachments,
)


def page(title, document_id, date_text, next_url=None):
    next_link = f'<a rel="next" href="{next_url}">Següent</a>' if next_url else ""
    return f'''<html><table class="AdvertisementBoardListPanel"><tbody>
    <tr><td class="class_name"><a href="/preview-document/{document_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procediment X</td>
    <td class="class_boardCategory">Anuncis</td><td class="class_description">Descripció original</td>
    <td class="class_dateFrom">{date_text}</td></tr></tbody></table>{next_link}</html>'''


class _Response:
    def __init__(self, text, url):
        self.text = text
        self.url = url

    def raise_for_status(self):
        return None


class VilaRodonaTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_original_metadata(self):
        html = page("Convocatòria de plaça d'administratiu", "11111111-1111-4111-8111-111111111111", "06/12/2026")
        rows, next_url = parse_board_page(html, BOARD_URL)
        self.assertIsNone(next_url)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatòria de plaça d'administratiu")
        self.assertEqual(rows[0]["categoria"], "Anuncis")
        self.assertEqual(rows[0]["procedimiento"], "Procediment X")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-06")
        self.assertIn("11111111-1111-4111-8111-111111111111", rows[0]["url"])

    def test_reader_follows_multiple_public_pages_and_deduplicates(self):
        second = "https://vila-rodona.eadministracio.cat/board/?page=2"
        first_html = page("Notice one", "11111111-1111-4111-8111-111111111111", "01/12/2026", second)
        second_html = page("Notice two", "22222222-2222-4222-8222-222222222222", "02/12/2026")
        adapter = VilaRodonaAyuntamientoAdapter("vila-rodona")
        with patch("municipio.adapters.vila_rodona.requests.get", side_effect=[
            _Response(first_html, BOARD_URL), _Response(second_html, second),
            _Response("<html></html>", "https://vila-rodona.eadministracio.cat/preview-document/11111111-1111-4111-8111-111111111111"),
            _Response("<html></html>", "https://vila-rodona.eadministracio.cat/preview-document/22222222-2222-4222-8222-222222222222"),
        ]):
            result = adapter.read_anuncios(BOARD_URL)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Notice one", "Notice two"])

    def test_project_parser_requires_official_rpuc_record(self):
        html = f'''<html><p>El Pla d'Ordenació Urbana Municipal de Vila-rodona va ser aprovat definitivament
        per la Comissió d'Urbanisme de Tarragona en data 20 de setembre del 2018.</p>
        <a href="/sites/vilarodona/files/recursos/normativa_poum.pdf">Normativa POUM</a>
        <a href="{"https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=veureExpedient&codiPublic=2012/049321/T"}">Document complert</a></html>'''
        records = parse_poum_page(html)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["fecha_aprob"], "2018-09-20")
        self.assertTrue(records[0]["url_documento"].startswith("https://"))
        self.assertEqual(records[0]["documentos"][0]["url"], "https://www.vila-rodona.cat/sites/vilarodona/files/recursos/normativa_poum.pdf")

    def test_notice_preview_pdf_is_kept_as_attachment(self):
        html = '<iframe title="Visualització del document Anunci" src="/preview/pdf/token.pdf"></iframe>'
        attachments = parse_preview_attachments(html, BOARD_URL)
        self.assertEqual(attachments[0]["url"], "https://vila-rodona.eadministracio.cat/preview/pdf/token.pdf")


if __name__ == "__main__":
    unittest.main()
