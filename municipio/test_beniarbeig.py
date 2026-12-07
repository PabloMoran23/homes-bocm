import unittest
from unittest.mock import patch

from municipio.adapters.beniarbeig import parse_bandos, parse_public_exposure
from municipio.gestiona_board import read_board


class BeniarbeigNoticeTests(unittest.TestCase):
    def test_public_exposure_parses_non_urbanism_notice(self):
        page = """
        <div class="entry-content">
          <h2>Exposición al público del Reglamento de Carrera Profesional – Expediente 931/2026</h2>
          <table><tr><th>Fase</th><th>Documentación</th><th>Fecha</th><th>Estado</th></tr>
            <tr><td>Exposición pública aprobación inicial</td>
              <td><a href="/wp-content/uploads/2026/11/2026_008550.pdf">Anuncio Boletín Oficial de la Provincia de Alicante</a></td>
              <td>10/11/2026</td><td>Exposición pública</td></tr>
          </table>
        </div>"""
        rows = parse_public_exposure(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["expediente"], "931/2026")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-10")
        self.assertIn("Reglamento", rows[0]["titulo"])
        self.assertTrue(rows[0]["url"].startswith("https://"))

    def test_bando_archive_parses_written_document_date(self):
        page = """
        <div class="entry-content"><p><a href="/wp-content/uploads/2026/06/bando.pdf">
          Bando de 8 de junio de 2026 – Cancelación de cuenta bancaria.</a></p></div>"""
        rows = parse_bandos(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_documento"], "2026-06-08")
        self.assertEqual(rows[0]["categoria"], "Bandos de Alcaldía")

    def test_shared_gestio_reader_collects_multiple_pages_and_non_urbanism(self):
        board_url = "https://beniarbeig.sedelectronica.es/board/"

        def row(doc_id, title):
            return (
                '<tr><td class="class_name">' + title + '</td>'
                '<td class="class_folderCode">EXP/1</td>'
                '<td class="class_folderName">Empleo público</td>'
                '<td class="class_boardCategory">Anuncios</td>'
                '<td class="class_description">Convocatoria de empleo municipal</td>'
                '<td class="class_dateFrom">01/12/2026</td>'
                '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
            )

        first = (
            '<table>' + row("00000000-0000-0000-0000-000000000001", "Convocatoria de auxiliar") + '</table>'
            + '<a class="more_results" id="pager" onclick="wicketAjaxGet(\'/page/2\')">Más</a>'
        )
        second = (
            '<ajax-response><component id="rows"><![CDATA['
            + row("00000000-0000-0000-0000-000000000002", "Lista provisional de empleo")
            + ']]></component></ajax-response>'
        )
        responses = iter((first, second))
        result = read_board(board_url, fetch=lambda request: next(responses), sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["titulo"], "Convocatoria de auxiliar")
        self.assertEqual(result.anuncios[1]["titulo"], "Lista provisional de empleo")


if __name__ == "__main__":
    unittest.main()
