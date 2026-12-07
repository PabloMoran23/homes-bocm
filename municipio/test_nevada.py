import unittest
from municipio.adapters.nevada import parse_moad_rows, parse_web_announcements
from municipio.gestiona_board import read_board


class NevadaNoticeReaderTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = '''<table id="idBandejaAnuncios:j_id104"><tbody>
        <tr><td>TA-9</td><td>14/04/2025</td><td>28/04/2025</td>
        <td>Bolsa de empleo municipal</td><td>Convocatoria de operario</td>
        <td>14/2025</td><td>Empleo público</td><td><a href="/anuncio/TA-9">Detalle</a></td></tr>
        </tbody></table>'''
        rows = parse_moad_rows(page, "https://moad.dipgra.es/board")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bolsa de empleo municipal")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-04-14")
        self.assertEqual(rows[0]["categoria"], "Empleo público")
        self.assertEqual(rows[0]["url"], "https://moad.dipgra.es/anuncio/TA-9")

    def test_shared_gestiona_reader_visits_second_page(self):
        first = '''<table><tr><td class="class_name">Aviso general</td>
        <td class="class_folderCode">A/1</td></tr></table>
        <a class="more_results" id="pager" href="#" onclick="wicketAjaxGet('/page-two')">Más</a>'''
        second = '''<table><tr><td class="class_name">Empleo público</td>
        <td class="class_folderCode">A/2</td></tr></table>'''
        visited = []

        def fetch(request):
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board(
            "https://nevada.sedelectronica.es/board/",
            fetch=fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(visited, [
            "https://nevada.sedelectronica.es/board/",
            "https://nevada.sedelectronica.es/page-two",
        ])
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Aviso general", "Empleo público"})

    def test_municipal_archive_date_is_iso(self):
        page = '''<ul class="listado"><li><a class="enlace_elemento" href="/participacion/anuncios/empleo/">Detalle</a>
        <div class="fecha_elemento">13 julio 2023</div><h3 class="titulo_elemento">Bolsa de empleo</h3></li></ul>'''
        rows = parse_web_announcements(page)
        self.assertEqual(rows[0]["fecha_publicacion"], "2023-07-13")
        self.assertEqual(rows[0]["url"], "https://www.nevada.es/participacion/anuncios/empleo/")


if __name__ == "__main__":
    unittest.main()
