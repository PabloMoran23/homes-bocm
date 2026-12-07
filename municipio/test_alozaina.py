from __future__ import annotations

import unittest

from municipio.adapters.alozaina import BOARD_URL, parse_page, read_board


def _notice(source_id: str, day: str, title: str, description: str) -> str:
    return f"""<table class="grid card-list-table">
    <tr><!-- listado de anuncios disponibles -->
      <td>{day}</td><td>{title}</td><td>Ayuntamiento de Alozaina</td>
      <td>{description}</td><td><form id="form_{source_id}">
        <input name="ID" value="{source_id}">
        <input id="ID_TKN{source_id}" value="token">
      </form></td>
    </tr></table>"""


class AlozainaAdapterTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_source_date(self):
        html = _notice(
            "1_2_SPT_3_X_4", "29/10/2026", "Anuncio",
            "Aprobación provisional de la Ordenanza fiscal reguladora de la tasa por derecho de examen.",
        )
        rows, next_page, has_listing = parse_page(html, BOARD_URL)
        self.assertTrue(has_listing)
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-10-29")
        self.assertIn("Ordenanza fiscal", rows[0]["descripcion"])
        self.assertIsNone(rows[0]["categoria"])

    def test_reads_all_pages_and_deduplicates(self):
        page1 = _notice("1_2_SPT_3_X_4", "01/02/2026", "Aviso A", "Descripción A") + (
            '<nav class="pagination"><a rel="next" href="?page=2">Siguiente</a></nav>'
        )
        page2 = _notice("5_6_SPT_7_X_8", "03/04/2026", "Aviso B", "Descripción B")
        pages = {BOARD_URL: page1, BOARD_URL + "?page=2": page2}
        class NoDocuments:
            @staticmethod
            def post(*args, **kwargs):
                class Response:
                    @staticmethod
                    def raise_for_status():
                        return None

                    @staticmethod
                    def json():
                        return []

                return Response()

        result = read_board(BOARD_URL, session=NoDocuments(), fetch_page=lambda url: pages[url])
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Aviso A", "Aviso B"])
        self.assertEqual([row["fecha_publicacion"] for row in result.anuncios], ["2026-02-01", "2026-04-03"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
