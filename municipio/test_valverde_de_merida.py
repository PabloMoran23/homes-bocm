import unittest
from unittest.mock import patch

from municipio.adapters.valverde_de_merida import ValverdeDeMeridaAdapter
from municipio.gestiona_board import read_board


class ValverdeArchiveTests(unittest.TestCase):
    def test_archive_keeps_non_employment_notice_and_normalizes_urls(self):
        page = '''<ul>
          <li>SUBVENCION DE DESARROLLO DE PUEBLOS INTELIGENTES
            (<a href="/repositorio/20231129132853.pdf">Ver</a>)</li>
          <li>PERIODO MEDIO DE PAGO GLOBAL A PROVEEDORES
            (<a href="http://http://valverdedemerida.es/repositorio/20201023140047.pdf">Ver</a>)</li>
          <li><a href="/ayuntamiento">Ayuntamiento</a></li>
        </ul>'''
        rows = ValverdeDeMeridaAdapter.parse_archive(page)
        self.assertEqual(len(rows), 2)
        self.assertTrue(any("SUBVENCION" in row["titulo"] for row in rows))
        self.assertTrue(all(row["url"].startswith("https://") for row in rows))
        self.assertTrue(all(row["id"].startswith("valverde-archive-") for row in rows))

    def test_current_board_and_archive_are_unioned(self):
        adapter = ValverdeDeMeridaAdapter("valverde-de-merida")
        board_result = type("R", (), {"anuncios": [{"id": "gestiona-id", "titulo": "aviso"}], "clicks": 2, "truncated": False})()
        archive_response = type("Response", (), {"text": '<li>SUBVENCION (<a href="/repositorio/20231129132853.pdf">Ver</a>)</li>', "raise_for_status": lambda self: None})()
        rss_response = type("Response", (), {"text": '<feed xmlns="http://www.w3.org/2005/Atom"></feed>', "raise_for_status": lambda self: None})()
        with patch("municipio.adapters.valverde_de_merida.read_board", return_value=board_result), patch(
            "municipio.adapters.valverde_de_merida.requests.get", side_effect=[archive_response, rss_response]
        ):
            result = adapter.read_anuncios("https://valverdedemerida.sedelectronica.es/board/")
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)

    def test_atom_archive_metadata_and_attachment(self):
        page = '''<feed xmlns="http://www.w3.org/2005/Atom"><entry>
          <title>Punto de Informacion Catastral.</title>
          <id>tag:dip-badajoz.es,2018-10-03:87</id>
          <updated>2018-10-02T22:00:00Z</updated>
          <link rel="alternate" href="https://valverdedemerida.es/ver_txt.php?pag=87"/>
          <content type="html"><![CDATA[Miércoles 3 octubre 2018. Punto de Información Catastral. <a href="http://valverdedemerida.es/repositorio/20180801091555.pdf">documento</a>]]></content>
        </entry></feed>'''
        rows = ValverdeDeMeridaAdapter.parse_rss(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2018-10-03")
        self.assertIn("Punto de Información Catastral", rows[0]["descripcion"])
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://valverdedemerida.es/repositorio/20180801091555.pdf")


class GestionaPaginationTests(unittest.TestCase):
    def test_reader_collects_rows_across_ajax_pages(self):
        row1 = '<tr><td class="class_name"><a href="https://valverdedemerida.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111">Notice one</a></td></tr>'
        row2 = '<tr><td class="class_name"><a href="https://valverdedemerida.sedelectronica.es/preview-document/22222222-2222-4222-8222-222222222222">Notice two</a></td></tr>'
        first = '<table class="AdvertisementBoardListPanel">' + row1 + '</table><a class="more_results" onclick="wicketAjaxGet(\'../?pageToken=next\')">more</a>'
        second = '<ajax-response>' + row2 + '</ajax-response>'
        calls = []

        def fake_fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(
            "https://valverdedemerida.sedelectronica.es/board/",
            fetch=fake_fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
