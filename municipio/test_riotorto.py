import unittest
from unittest.mock import patch

from municipio.adapters.riotorto import ARCHIVE_URL, SIOTUGA_BASE, RiotortoAyuntamientoAdapter
from municipio.gestiona_board import BoardResult


PAGE_ONE = '''<div class="view-content"><table><caption>Emprego</caption><tbody>
<tr><td>BASES SELECCIÓN PEÓN</td><td><a href="/files/bases.pdf">Bases. Prazo fin: 09 de outubro de 2026</a></td></tr>
</tbody></table></div><ul class="pager"><li><a rel="next" href="?page=1">Next</a></li></ul>'''
PAGE_TWO = '''<div class="view-content"><table><caption>Ordenanzas</caption><tbody>
<tr><td>ORDENANZA DO PADRÓN</td><td><a href="/files/ordenanza.pdf">Texto aprobado</a></td></tr>
</tbody></table></div>'''


class RiotortoAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = RiotortoAyuntamientoAdapter("riotorto")

    def test_archive_preserves_non_urbanism_category_and_attachment(self):
        rows, next_url = self.adapter.parse_archive_page(PAGE_ONE, ARCHIVE_URL)
        self.assertEqual(next_url, "https://concelloderiotorto.gal/gl/documentacion?page=1")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Emprego")
        self.assertEqual(rows[0]["fecha_publicacion"], None)
        self.assertEqual(rows[0]["fecha_fin"], "2026-10-09")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://concelloderiotorto.gal/files/bases.pdf")

    def test_read_anuncios_follows_archive_pagination_and_unions_board(self):
        board = BoardResult(
            board_url="https://riotorto.sedelectronica.gal/board/",
            anuncios=[{"id": "board-1", "titulo": "PLAN ANTIFRAUDE", "url": "https://riotorto.sedelectronica.gal/preview-document/1"}],
            clicks=2,
            truncated=False,
        )
        pages = {
            ARCHIVE_URL: PAGE_ONE,
            "https://concelloderiotorto.gal/gl/documentacion?page=1": PAGE_TWO,
        }
        with patch("municipio.adapters.riotorto.read_board", return_value=board), patch.object(
            self.adapter, "_fetch_archive", side_effect=lambda url: pages[url]
        ) as fetch:
            result = self.adapter.read_anuncios(board.board_url)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 4)
        self.assertEqual(fetch.call_count, 2)
        self.assertEqual({row["categoria"] for row in result.anuncios if row.get("fuente") == "archivo_municipal"}, {"Emprego", "Ordenanzas"})
        self.assertIn("board-1", {row["id"] for row in result.anuncios})

    def test_planning_inventory_keeps_official_dates_and_documents(self):
        inventory = [{
            "id": "28453", "docnome": "PLAN BÁSICO MUNICIPAL DO CONCELLO DE RIOTORTO",
            "figura": "Plan Básico Municipal", "fechaaddef": "2022-08-31",
            "fechabop": "2022-09-30", "fechadog": "2022-09-09",
        }]
        details = {"28453": {
            "datos_xerais": {
                "id": "28453", "denominacion": "PLAN BÁSICO MUNICIPAL DO CONCELLO DE RIOTORTO",
                "figura": "Plan Básico Municipal", "fechaaddef": "2022-08-31",
                "fechabop": "2022-09-30", "fechadog": "2022-09-09",
                "filesroot": "documentos/urbanismo/", "folder": "RIOTORTO",
            },
            "elementos": [{"description": "NORMATIVA", "componentes": [
                {"pathesperado": "28453no001.pdf", "descripcion": "Normativa"}
            ]}],
        }}
        rows = self.adapter.parse_planning_records(inventory, details)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_aprob"], "2022-08-31")
        self.assertEqual(rows[0]["fecha_publicacion"], "2022-09-09")
        self.assertEqual(rows[0]["documentos"][0]["url"], SIOTUGA_BASE + "documentos/urbanismo/RIOTORTO/documents/28453no001.pdf")


if __name__ == "__main__":
    unittest.main()
