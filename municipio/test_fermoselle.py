import unittest

from municipio.adapters.fermoselle import parse_plau
from municipio.gestiona_board import parse_rows, read_board


class FermoselleParserTests(unittest.TestCase):
    def test_plau_preserves_municipal_planning_metadata(self):
        html = """
        <table><tr><th>Libro</th></tr>
        <tr><td>PU</td><td>NUM</td><td>10/05/2005</td><td>16/11/2004</td>
        <td>NORMAS URBANÍSTICAS MUNICIPALES</td>
        <td><a onclick="doGoBoletin('282798', '49065-PU-20050510-282798')"></a>
        <a href="/PlanPublica/openDocuIndice.do?cDocId=282798"></a></td></tr></table>
        """
        [record] = parse_plau(html)
        self.assertEqual(record["id"], "fermoselle-plau-282798")
        self.assertEqual(record["fecha_publicacion"], "2005-05-10")
        self.assertEqual(record["fecha_acuerdo"], "2004-11-16")
        self.assertEqual(record["instrumento_original"], "NUM")

    def test_non_urbanism_notice_is_preserved(self):
        html = '''<table><tr><td class="class_name">CONVOCATORIA DE PERSONAL</td>
        <td class="class_folderCode">EXP-4</td><td class="class_boardCategory">Empleo</td>
        <td><a href="https://fermoselle.sedelectronica.es/preview-document/11111111-2222-3333-4444-555555555555">PDF</a></td></tr></table>'''
        [record] = parse_rows(html, "https://fermoselle.sedelectronica.es/board/")
        self.assertEqual(record["titulo"], "CONVOCATORIA DE PERSONAL")
        self.assertEqual(record["categoria"], "Empleo")
        self.assertEqual(record["expediente"], "EXP-4")

    def test_notice_reader_paginates_multiple_pages(self):
        first = '''<table><tr><td class="class_name">Primer anuncio</td><td><a href="https://fermoselle.sedelectronica.es/preview-document/11111111-2222-3333-4444-555555555555">PDF</a></td></tr></table><a class="more_results" href="#" onclick="wicketAjaxGet('/next')">Mostrar más</a>'''
        second = '''<table><tr><td class="class_name">Segundo anuncio</td><td><a href="https://fermoselle.sedelectronica.es/preview-document/aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee">PDF</a></td></tr></table>'''
        pages = iter((first, second))
        result = read_board(
            "https://fermoselle.sedelectronica.es/board/",
            fetch=lambda request: next(pages),
            sleep=lambda _: None,
        )
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Primer anuncio", "Segundo anuncio"})


if __name__ == "__main__":
    unittest.main()
