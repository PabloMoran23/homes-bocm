from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.el_bonillo import _capture_list, parse_listing


def listing(ids, page_options=("0",), dates="01/02/2025 - 10/02/2025"):
    rows = "".join(
        f'<tr><td><a href="anuncio.aspx?id={notice_id}"><img alt="Notice {notice_id}"></a></td>'
        f'<td><span>{dates}</span></td><td>Notice {notice_id}</td></tr>'
        for notice_id in ids
    )
    options = "".join(f'<option value="{page}">Página {int(page)+1} de {len(page_options)}</option>' for page in page_options)
    return f'''<html><form><input type="hidden" name="__VIEWSTATE" value="state"></form>
      <table class="gridview">{rows}</table><select name="ctl00$ddlPaginaAnuncios">{options}</select></html>'''


class FakeResponse:
    def __init__(self, text, url):
        self.text = text
        self.url = url

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self):
        self.headers = {}
        self.posts = 0

    def get(self, url, timeout):
        return FakeResponse(listing(["1001"], ("0", "1")), url)

    def post(self, url, data, timeout):
        self.posts += 1
        return FakeResponse(listing(["1002"], ("0", "1")), url)


class ElBonilloParserTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_exposure_dates(self):
        html = listing(["501"], dates="09/03/2025 - 28/03/2025")
        records, pages = parse_listing(html, "https://elbonillo.sedipualba.es/tablondeanuncios/default.aspx", archive=False)
        self.assertEqual(pages, ["0"])
        self.assertEqual(records[0]["titulo"], "Notice 501")
        self.assertEqual(records[0]["fecha_inicio_exposicion"], "2025-03-09")
        self.assertEqual(records[0]["fecha_fin"], "2025-03-28")
        self.assertEqual(records[0]["url"], "https://elbonillo.sedipualba.es/tablondeanuncios/anuncio.aspx?id=501")

    def test_visits_and_unions_all_pages(self):
        session = FakeSession()
        with patch("municipio.adapters.el_bonillo.time.sleep"):
            records, pages, truncated = _capture_list(
                session,
                "https://elbonillo.sedipualba.es/tablondeanuncios/default.aspx",
                archive=False,
                delay_s=0,
                evidence_dir=None,
            )
        self.assertEqual(pages, 2)
        self.assertFalse(truncated)
        self.assertEqual(session.posts, 1)
        self.assertEqual([row["documento_id"] for row in records], ["1001", "1002"])

    def test_rejects_missing_official_table(self):
        with self.assertRaises(ValueError):
            parse_listing("<html>denied</html>", "https://elbonillo.sedipualba.es/tablondeanuncios/default.aspx", archive=False)


if __name__ == "__main__":
    unittest.main()
