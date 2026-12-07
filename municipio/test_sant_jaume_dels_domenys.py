from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.gestiona_board import BoardResult
from municipio.adapters.sant_jaume_dels_domenys import (
    ARCHIVE_URL,
    SantJaumeDelsDomenysAdapter,
    parse_planning_inventory,
    read_legacy_archive,
)


class MunicipalArchiveTests(unittest.TestCase):
    def test_planning_inventory_keeps_official_detail_links_without_inferred_dates(self):
        rows = parse_planning_inventory("""
        <div class="CNoticia2"><h2><a href="20151009/pla-sector.aspx">Pla parcial sector A</a></h2></div>
        <div class="CNoticia2"><h2><a href="20170619/parcel-la.aspx">Reparcel·lació</a></h2></div>
        """)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["codigo_ine"], "43137")
        self.assertEqual(rows[0]["url_documento"], "https://www.santjaumedelsdomenys.cat/20151009/pla-sector.aspx")
        self.assertNotIn("fecha", rows[0])
        self.assertNotIn("lat", rows[0])

    def test_reads_all_archive_pages_and_keeps_non_urbanism_notices(self):
        page1 = """
        <h2><a href="20241113/ban-131114-avis.aspx">BAN: 13.11.14 Avís als veïns</a></h2>
        <a href="revcms_render.aspx?page=2">Següent</a>
        """
        page2 = """
        <h2><a href="20140828/edicte-280814-pla-especial.aspx">EDICTE: 28.08.14 Pla Especial</a></h2>
        """
        detail1 = """
        <div class="CNoticiaSola">13-11-2024 <h1>BAN: 13.11.14 Avís als veïns</h1>
        <p>Avís municipal a tots els veïns i veïnes.</p>
        <a href="revcms_render_binary_galeria.aspx?tipo=11">BAN en PDF</a></div>
        """
        detail2 = "<div class='CNoticiaSola'><p>Informació de planejament.</p></div>"
        payloads = {
            ARCHIVE_URL: page1,
            "https://www.santjaumedelsdomenys.cat/revcms_render.aspx?page=2": page2,
            "https://www.santjaumedelsdomenys.cat/20241113/ban-131114-avis.aspx": detail1,
            "https://www.santjaumedelsdomenys.cat/20140828/edicte-280814-pla-especial.aspx": detail2,
        }
        visited: list[str] = []

        def fake_fetch(url: str) -> str:
            visited.append(url)
            return payloads[url]

        rows, pages, truncated = read_legacy_archive(fetch=fake_fetch)
        self.assertEqual(pages, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["categoria"], "BAN")
        self.assertEqual(rows[0]["fecha_publicacion"], "2024-11-13")
        self.assertIn("veïns", rows[0]["descripcion"])
        self.assertEqual(rows[0]["adjuntos"][0]["titulo"], "BAN en PDF")
        self.assertTrue(rows[0]["url"].startswith("https://"))
        self.assertEqual(len(visited), 4)

    def test_repeated_archive_page_is_truncated(self):
        page = '<h2><a href="20190122/ban.aspx">BAN: Avís</a></h2><a href="?page=2">Següent</a>'
        calls = []

        def fake_fetch(url: str) -> str:
            calls.append(url)
            return page

        _, pages, truncated = read_legacy_archive(archive_url=ARCHIVE_URL, fetch=fake_fetch, max_pages=5)
        self.assertEqual(pages, 2)
        self.assertTrue(truncated)
        self.assertEqual(len(calls), 3)  # two listings and the first linked detail

    def test_combines_shared_gestiona_board_with_archive(self):
        board_row = {
            "id": "gestiona-board-1",
            "titulo": "Anunci actual",
            "url": "https://santjaumedelsdomenys.eadministracio.cat/preview-document/1",
        }
        archive_row = {
            "id": "sjd-archive-1",
            "titulo": "BAN: avís veïnal",
            "url": "https://www.santjaumedelsdomenys.cat/20190122/ban.aspx",
            "fecha_publicacion": "2019-01-22",
        }
        adapter = SantJaumeDelsDomenysAdapter("sant-jaume-dels-domenys", {}, "https://example.test")
        with patch(
            "municipio.adapters.sant_jaume_dels_domenys.read_board",
            return_value=BoardResult("https://board.test/", [board_row], 1, False),
        ), patch(
            "municipio.adapters.sant_jaume_dels_domenys.read_legacy_archive",
            return_value=([archive_row], 2, False),
        ):
            result = adapter.read_anuncios("https://board.test/")
        self.assertEqual({row["id"] for row in result.anuncios}, {"gestiona-board-1", "sjd-archive-1"})
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 3)

    def test_board_failure_keeps_archive_rows_and_marks_partial(self):
        archive_row = {
            "id": "sjd-archive-2",
            "titulo": "BAN: avís veïnal",
            "url": "https://www.santjaumedelsdomenys.cat/20190122/ban.aspx",
        }
        adapter = SantJaumeDelsDomenysAdapter("sant-jaume-dels-domenys", {}, "https://example.test")
        with patch(
            "municipio.adapters.sant_jaume_dels_domenys.read_board",
            side_effect=OSError("board temporarily unavailable"),
        ), patch(
            "municipio.adapters.sant_jaume_dels_domenys.read_legacy_archive",
            return_value=([archive_row], 1, False),
        ):
            result = adapter.read_anuncios("https://board.test/")
        self.assertEqual([row["id"] for row in result.anuncios], ["sjd-archive-2"])
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
