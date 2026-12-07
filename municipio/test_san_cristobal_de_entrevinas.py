import unittest
from types import SimpleNamespace
from unittest.mock import patch

from municipio.adapters.san_cristobal_de_entrevinas import (
    SanCristobalDeEntrevinasAdapter,
    parse_municipal_archive,
    parse_planning_register,
)
from municipio.gestiona_board import BoardResult


class SanCristobalAdapterTests(unittest.TestCase):
    def test_planning_register_keeps_documented_dates_and_rows(self):
        html = """
        <h1>Listado de Documentos SAN CRISTÓBAL DE ENTREVIÑAS</h1>
        <p>Código INE: 49187</p><table>
        <tr><th>Libro</th><th>Instrumento</th><th>Fecha de publicación</th><th>Fecha de acuerdo</th><th>Título</th></tr>
        <tr><td>GU</td><td>PAU</td><td>28/01/2020</td><td>27/11/2019</td><td>PROYECTO DE ACTUACIÓN U.A.1</td></tr>
        </table>
        """
        rows = parse_planning_register(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2020-01-28")
        self.assertEqual(rows[0]["fecha_acuerdo"], "2019-11-27")

    def test_notice_archive_pagination_and_non_urban_notice(self):
        first = '''<a href="/index.php/tablon-de-anuncios/101-acuerdo">Acuerdo del Pleno</a>
        <nav class="pagination"><a href="?start=1" rel="next">Siguiente</a></nav>'''
        second = '<a href="/index.php/tablon-de-anuncios/102-empleo">Convocatoria de empleo público</a>'
        cards, pages = parse_municipal_archive(first, "https://aytosancristobale.es/index.php/tablon-de-anuncios")
        self.assertEqual(cards[0]["titulo"], "Acuerdo del Pleno")
        self.assertEqual(pages, ["https://aytosancristobale.es/index.php/tablon-de-anuncios?start=1"])
        cards_second, _ = parse_municipal_archive(second, "https://aytosancristobale.es/index.php/tablon-de-anuncios?start=1")
        self.assertEqual(cards_second[0]["titulo"], "Convocatoria de empleo público")

        responses = {
            "https://aytosancristobale.es/index.php/tablon-de-anuncios": first,
            "https://aytosancristobale.es/index.php/tablon-de-anuncios?start=1": second,
            "https://aytosancristobale.es/index.php/tablon-de-anuncios/101-acuerdo": "<article><h1>Acuerdo del Pleno</h1><p>Texto oficial</p></article>",
            "https://aytosancristobale.es/index.php/tablon-de-anuncios/102-empleo": "<article><h1>Convocatoria de empleo público</h1><p>Bases</p></article>",
        }

        class FakeSession:
            headers = {}

            def get(self, url, timeout):
                return SimpleNamespace(
                    url=url,
                    text=responses[url],
                    raise_for_status=lambda: None,
                )

        board = BoardResult("https://aytosancristobale.sedelectronica.es/board/", [], 0, False)
        adapter = SanCristobalDeEntrevinasAdapter("san-cristobal-de-entrevinas")
        with patch("municipio.adapters.san_cristobal_de_entrevinas.read_board", return_value=board), patch(
            "municipio.adapters.san_cristobal_de_entrevinas.requests.Session", return_value=FakeSession()
        ):
            result = adapter.read_anuncios(board.board_url)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertTrue(any("empleo público" in row["titulo"].lower() for row in result.anuncios))


if __name__ == "__main__":
    unittest.main()
