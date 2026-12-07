import unittest

from municipio.adapters.ataun import (
    _listing_details,
    _pagination_links,
    _parse_employment_detail,
    _parse_public_board,
    _walk_listing,
)


class AtaunAdapterTests(unittest.TestCase):
    def test_non_urbanism_employment_notice_keeps_dates_and_attachment(self):
        html = """
        <html><body><h1>Expediente OPERARIO</h1>
        <p>Periodo de inscripción 25/03/2023 - 26/04/2023</p>
        <a href="https://ssl7.gipuzkoa.net/convocatorias/seleccion/apuntes/base.pdf">Bases</a>
        </body></html>
        """
        row = _parse_employment_detail(
            html, "https://erakunde.egoitza.gipuzkoa.eus/WAS/CORP/LLEHautaketaProzesuakWEB/concursosAytos/5963/0/15/ver",
            "(OPERARIO)", "5963",
        )
        self.assertEqual(row["categoria"], "Ofertas de empleo público")
        self.assertEqual(row["titulo"], "OPERARIO")
        self.assertEqual(row["fecha_inicio_inscripcion"], "2023-03-25")
        self.assertEqual(row["fecha_fin_inscripcion"], "2023-04-26")
        self.assertEqual(row["adjuntos"][0]["url"], "https://ssl7.gipuzkoa.net/convocatorias/seleccion/apuntes/base.pdf")
        self.assertTrue(row["id"].startswith("ataun-empleo-gipuzkoa-"))

    def test_follows_pagination_pages_and_extracts_notices(self):
        first = """<a rel="next" href="?page=2">Siguiente</a>
        <a href="/WAS/CORP/LLEHautaketaProzesuakWEB/concursosAytos/5961/0/15/ver">Auxiliar</a>"""
        second = """<a href="/WAS/CORP/LLEHautaketaProzesuakWEB/concursosAytos/6594/0/15/ver">2024/ILAK/0001</a>"""
        next_page = _pagination_links(_soup_for_test(first), "https://example.test/list")
        self.assertEqual(next_page, ["https://example.test/list?page=2"])
        fixtures = {
            "https://example.test/list": (first, "https://example.test/list"),
            "https://example.test/list?page=2": (second, "https://example.test/list?page=2"),
        }
        pages, truncated = _walk_listing(
            "https://example.test/list", lambda url: fixtures[url]
        )
        self.assertFalse(truncated)
        self.assertEqual(len(pages), 2)
        rows = [item for page_url, body in pages for item in _listing_details(body, page_url)]
        self.assertEqual([row[0] for row in rows], ["5961", "6594"])

    def test_official_empty_exposure_board_is_confirmed(self):
        rows, truncated = _parse_public_board(
            "<h1>Exposición pública</h1><p>No se han encontrado expedientes.</p>",
            "https://erakunde.egoitza.gipuzkoa.eus/?De=01515",
        )
        self.assertEqual(rows, [])
        self.assertFalse(truncated)


def _soup_for_test(html):
    from bs4 import BeautifulSoup
    return BeautifulSoup(html, "html.parser")


if __name__ == "__main__":
    unittest.main()
