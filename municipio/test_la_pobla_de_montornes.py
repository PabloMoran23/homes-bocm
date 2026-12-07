import unittest
import urllib.request

from municipio.adapters.la_pobla_de_montornes import _DocumentLinks, _web_notice_rows
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://lapoblademontornes.eadministracio.cat/board/"


class LaPoblaBoardTests(unittest.TestCase):
    def test_real_non_urbanism_notice_fields_and_source_uuid(self):
        # Row captured from the live official board on 2026-12-05. Assertions
        # check source semantics independently of the adapter's network path.
        source_row = '''<tr><td class="class_name"><a href="/preview-document/110b78e4-d774-4602-bd15-ff18c5459e9a">Anunci Bases Carnaval La Pobla de Montornès 2027</a></td>
        <td class="class_folderCode">2925/2026</td><td class="class_folderName">Festes</td>
        <td class="class_boardCategory">Anuncis</td><td class="class_description">Anunci aprovació Bases de Participació Carnaval de La Pobla de Montornès 2027</td>
        <td class="class_dateFrom">24/11/2026</td></tr>'''
        row = parse_rows(source_row, BOARD)[0]
        self.assertEqual(row["documento_id"], "110b78e4-d774-4602-bd15-ff18c5459e9a")
        self.assertEqual(row["titulo"], "Anunci Bases Carnaval La Pobla de Montornès 2027")
        self.assertEqual(row["expediente"], "2925/2026")
        self.assertEqual(row["procedimiento"], "Festes")
        self.assertEqual(row["categoria"], "Anuncis")
        self.assertEqual(row["fecha_publicacion"], "2026-11-24")
        self.assertTrue(row["url"].startswith("https://lapoblademontornes.eadministracio.cat/preview-document/"))

    def test_shared_reader_visits_next_page_and_keeps_all_subjects(self):
        first = '''<table><tr><td class="class_name"><a href="/preview-document/00000000-0000-0000-0000-000000000001">Convocatòria Ple ordinari</a></td>
        <td class="class_folderCode">PL/2026/11</td><td class="class_folderName">El ple</td>
        <td class="class_boardCategory">Òrgans de govern</td><td class="class_description">Convocatòria</td>
        <td class="class_dateFrom">04/12/2026</td></tr></table>
        <a class="more_results" href="#" onclick="wicketAjaxGet('/board/page2')">Més</a>'''
        second = '''<table><tr><td class="class_name"><a href="/preview-document/00000000-0000-0000-0000-000000000002">Aprovació inicial planejament</a></td>
        <td class="class_folderCode">URB/2026/3</td><td class="class_folderName">Urbanisme</td>
        <td class="class_boardCategory">Urbanisme</td><td class="class_description">Acord</td>
        <td class="class_dateFrom">03/12/2026</td></tr></table>'''

        def fetch(request: urllib.request.Request) -> str:
            return first if request.full_url == BOARD else second

        result = read_board(BOARD, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], [
            "Convocatòria Ple ordinari", "Aprovació inicial planejament"
        ])

    def test_real_municipal_offer_page_content_is_retained(self):
        # The structure and text below are from the currently published
        # municipal Tauler d'anuncis page, captured 2026-12-05.
        body = '''<article><div class="entry-content"><h1>Tauler d’anuncis</h1>
        <div class="et_pb_text et_pb_text_1"><p>Les empreses poden publicar ofertes.</p></div>
        <div class="et_pb_text et_pb_text_2"><div class="et_pb_text_inner">
        <p><strong>Aluminis Gibert</strong>, empresa ubicada a la Pobla de Montornès, busca un/a tècnic/a de fusteria d’alumini.</p>
        <p>La feina inclou preparar pressupostos i gestionar comandes.</p>
        <p>L’Ajuntament de la Pobla de Montornès fa difusió d’aquesta oferta.</p>
        </div></div></div></article>'''
        rows = _web_notice_rows(body.encode(), "https://www.lapoblademontornes.cat/tauler-danuncis/")
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["titulo"], "Aluminis Gibert, empresa ubicada a la Pobla de Montornès, busca un/a tècnic/a de fusteria d’alumini.")
        self.assertIn("gestionar comandes", row["descripcion"])
        self.assertEqual(row["fecha_publicacion"], None)
        self.assertEqual(row["fuente_url"], "https://www.lapoblademontornes.cat/tauler-danuncis/")

    def test_unrecognized_or_empty_offers_are_not_complete(self):
        with self.assertRaises(ValueError):
            _web_notice_rows(b"<html><h1>Changed layout</h1></html>", "https://www.lapoblademontornes.cat/tauler-danuncis/")
        with self.assertRaises(ValueError):
            _web_notice_rows("<h1>Tauler d’anuncis</h1><div class='et_pb_text et_pb_text_2'></div>".encode(), "https://www.lapoblademontornes.cat/tauler-danuncis/")

    def test_document_page_exposes_preview_and_download_attachments(self):
        parser = _DocumentLinks()
        parser.feed('''<iframe src="/preview/pdf/document.pdf"></iframe>
        <a href="/download?token=abc"><span>Descarregar una còpia</span></a>''')
        self.assertEqual(parser.urls, ["/preview/pdf/document.pdf", "/download?token=abc"])


if __name__ == "__main__":
    unittest.main()
