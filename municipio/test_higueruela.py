from __future__ import annotations

import unittest
from urllib.parse import parse_qs

from municipio.adapters.higueruela import (
    ARCHIVE,
    BOARD,
    RSS,
    HigueruelaAyuntamientoAdapter,
    _page_values,
    parse_board_page,
)


def _row(code: str, title: str, dates: str) -> str:
    return f'''<tbody><tr><td><a href="{BOARD.replace('default.aspx', 'anuncio.aspx')}?id={code}">abrir</a></td>
    <td><span id="ctl00_ctl00_cphM_cph_repAnuncios_ctl00_lblFecha">{dates}</span></td><td>{title}</td></tr></tbody>'''


def _page(rows: str, options: str = "") -> str:
    return f'''<form><input type="hidden" name="__VIEWSTATE" value="state1"/>
    <input type="hidden" name="__EVENTVALIDATION" value="valid"/>
    <select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">{options}</select>{rows}</form>'''


class HigueruelaParserTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_official_dates_and_identity(self) -> None:
        page = _page(_row("74325", "EDICTO PADRON GUARDERÍA", "03/12/2026 - 05/03/2027"))
        notices = parse_board_page(page)
        self.assertEqual(len(notices), 1)
        self.assertEqual(notices[0]["id"], "higueruela-sedipualba-74325")
        self.assertEqual(notices[0]["titulo"], "EDICTO PADRON GUARDERÍA")
        self.assertEqual(notices[0]["fecha_publicacion"], "2026-12-03")
        self.assertEqual(notices[0]["fecha_fin"], "2027-03-05")
        self.assertTrue(notices[0]["url"].startswith("https://"))

    def test_page_selector_is_exposed(self) -> None:
        page = _page("", '<option value="0">Página 1 de 2</option><option value="1">Página 2 de 2</option>')
        _, values = _page_values(page)
        self.assertEqual(values, ["0", "1"])

    def test_reader_posts_second_page_and_unions_all_public_sources(self) -> None:
        first = _page(_row("100", "Aviso municipal general", "01/02/2025 - 10/02/2025"),
                      '<option value="0">Página 1 de 2</option><option value="1">Página 2 de 2</option>')
        second = _page(_row("101", "Acta municipal", "03/02/2025 - 11/02/2025"))
        detail_pages = {
            "100": '<div id="leer"><div>Expuesto actualmente desde el día 01/02/2025 al 10/02/2025</div><h2>Aviso municipal general</h2><span>Código de anuncio: 100</span></div>',
            "101": '<div id="leer"><div>Expuesto anteriormente desde el día 03/02/2025 al 11/02/2025</div><h2>Acta municipal</h2><span>Código de anuncio: 101</span></div>',
        }
        calls = []

        def fake_fetch(url: str, **kwargs) -> bytes:
            calls.append((url, kwargs.get("data")))
            if url == BOARD:
                if kwargs.get("data"):
                    posted = parse_qs(kwargs["data"].decode())
                    self.assertEqual(posted["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"], ["1"])
                    return second.encode()
                return first.encode()
            if url == ARCHIVE:
                return b"<html><body>Sin anuncios</body></html>"
            if url == RSS:
                return b'<?xml version="1.0"?><rss><channel></channel></rss>'
            code = url.split("id=")[-1]
            return detail_pages[code].encode()

        result = HigueruelaAyuntamientoAdapter("higueruela").read_anuncios(BOARD, fetch=fake_fetch)
        self.assertFalse(result.truncated)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"100", "101"})
        self.assertEqual(result.clicks, 6)  # three list pages, RSS and two detail pages
        self.assertTrue(any(url == BOARD and data for url, data in calls))


if __name__ == "__main__":
    unittest.main()
