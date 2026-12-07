import unittest
from unittest.mock import patch

from municipio.adapters.piera import PieraAyuntamientoAdapter, parse_notice_attachments, parse_planning_inventory
from municipio.gestiona_board import parse_rows, read_board


class PieraAdapterTests(unittest.TestCase):
    def test_planning_inventory_has_current_instrument_and_official_documents(self):
        html = """
        <h1>Urbanisme - Normes subsidiàries</h1>
        <p>L'Ajuntament es veu obligat a aplicar el Text refós de les normes subsidiàries de planejament.</p>
        <p>El Tribunal ha declarat nul l'actual POUM.</p>
        <a href="/media/repository/pdf/obres/poum_i_normes/normes.pdf">Text refós de les normes subsidiàries (750 KB)</a>
        <a href="/media/repository/pdf/sentencies.pdf">Sentències del Tribunal Superior de Justicia de Catalunya i Tribunal Suprem</a>
        """
        row = parse_planning_inventory(html)[0]
        self.assertEqual(row["codigo_ine"], "08161")
        self.assertEqual(row["fecha_publicacion"], None)
        self.assertEqual(len(row["documentos"]), 2)
        self.assertTrue(all(d["url"].startswith("https://") for d in row["documentos"]))

    def test_non_urbanism_notice_is_preserved(self):
        html = '''<table><tr><td class="class_name">Acta del procés de selecció de personal</td>
        <td class="class_folderCode">5383/2026</td><td class="class_folderName">Seleccions de Personal</td>
        <td class="class_boardCategory">Anuncis</td><td class="class_dateFrom">04/12/2026</td>
        <td><a href="/preview-document/79c7e7e1-b791-4eeb-bf89-ceed420c9172">document</a></td></tr></table>'''
        row = parse_rows(html, "https://piera.eadministracio.cat/board/")[0]
        self.assertIn("selecció de personal", row["titulo"])
        self.assertEqual(row["fecha_publicacion"], "2026-12-04")
        self.assertEqual(row["expediente"], "5383/2026")

    def test_notice_pdf_attachment_is_absolute_and_official(self):
        page = '<div id="pdfPreview"><iframe title="Acta de selecció" src="/preview/pdf/signed-document"></iframe></div>'
        attachment = parse_notice_attachments(page, "https://piera.eadministracio.cat/preview-document/example")
        self.assertEqual(attachment, [{
            "titulo": "Acta de selecció",
            "url": "https://piera.eadministracio.cat/preview/pdf/signed-document",
        }])

    def test_shared_reader_follows_multiple_pages(self):
        first = '''<table><tr><td class="class_name">Edicte d'ajuts</td>
        <td class="class_dateFrom">01/12/2026</td><td><a href="/preview-document/11111111-1111-1111-1111-111111111111">doc</a></td></tr></table>
        <a class="more_results" href="#" onclick="wicketAjaxGet('/next?page=1')">Més</a>'''
        second = '''<ajax-response><component id="items"><![CDATA[<table><tr><td class="class_name">Borsa de treball</td>
        <td class="class_dateFrom">02/12/2026</td><td><a href="/preview-document/22222222-2222-2222-2222-222222222222">doc</a></td></tr></table>]]></component></ajax-response>'''
        responses = iter([first, second])
        result = read_board(
            "https://piera.eadministracio.cat/board/",
            delay_s=0,
            fetch=lambda request: next(responses),
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)

    def test_adapter_marks_unreadable_official_legacy_archive_partial(self):
        adapter = PieraAyuntamientoAdapter("piera")
        from municipio.gestiona_board import BoardResult
        with patch("municipio.adapters.piera.read_board", return_value=BoardResult(
            "https://piera.eadministracio.cat/board/", [{"id": "one"}], 0, False
        )):
            result = adapter.read_anuncios("https://piera.eadministracio.cat/board/")
        self.assertEqual(len(result.anuncios), 1)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
