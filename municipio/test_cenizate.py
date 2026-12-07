import unittest
from unittest.mock import patch

from municipio.adapters.cenizate import (
    SEDE_BOARD, WEB_ARCHIVE, collect_notices, parse_sede, parse_web_archive,
)

BOARD = """
<table class="gridview">
  <tr><th>Documento</th><th>Fechas</th><th>Anuncio</th></tr>
  <tr><td><a href="anuncio.aspx?id=1">Ver</a></td><td>01/01/2024 - 15/01/2024</td><td>PRESUPUESTO</td></tr>
  <tr><td><a href="anuncio.aspx?id=2">Ver</a></td><td>02/01/2024 - 16/01/2024</td><td>Selección de personal</td></tr>
</table>
"""
ARCHIVE = "<main><table>" + "".join(
    f'<tr><td><a href="/anuncios/{number}/">Aviso {number}</a></td><td>{number:02d}-01-2024</td></tr>'
    for number in range(1, 10)
) + "</table></main>"


class CenizateParserTests(unittest.TestCase):
    def test_sede_captures_non_employment_notice_and_document_id(self):
        rows = parse_sede(BOARD)
        self.assertTrue(any("PRESUPUESTO" in r["titulo"] for r in rows))
        self.assertTrue(any("personal" in r["titulo"].lower() for r in rows))
        self.assertEqual(len({r["id"] for r in rows}), len(rows))
        self.assertTrue(all(r["url"].startswith("https://") for r in rows))

    def test_archive_has_publication_dates(self):
        rows = parse_web_archive(ARCHIVE)
        self.assertGreaterEqual(len(rows), 9)
        self.assertTrue(all(r["fecha_publicacion"] for r in rows))

    def test_follows_all_exposed_archive_pages(self):
        first = '<main><table><tr><th>Título</th><th>Fecha</th></tr><tr><td><a href="https://cenizate.es/a/">A</a></td><td>01-01-2024</td></tr></table><a rel="next" href="/anuncios/page/2/">Siguiente</a></main>'
        second = '<main><table><tr><th>Título</th><th>Fecha</th></tr><tr><td><a href="https://cenizate.es/b/">B</a></td><td>02-01-2024</td></tr></table></main>'
        with patch("municipio.adapters.cenizate._get", side_effect=[second]), patch(
            "municipio.adapters.cenizate._details", side_effect=lambda session, row: row
        ):
            rows, pages, truncated = collect_notices(None, BOARD, first)
        archive_rows = [r for r in rows if r["fuente"] == "cenizate_web_archive"]
        self.assertEqual({r["titulo"] for r in archive_rows}, {"A", "B"})
        self.assertEqual(pages, 3)  # sede + both archive pages
        self.assertFalse(truncated)


if __name__ == "__main__":
    unittest.main()
