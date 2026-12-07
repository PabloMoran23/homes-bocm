"""Deterministic tests for Pol's official municipal notice board adapter."""
import unittest
from unittest.mock import patch

from municipio.adapters.pol import BOARD_URL, _read_list, parse_notice_rows


def notice_row(document_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://concellopol.sedelectronica.gal/preview-document/{document_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1/2026</td>
      <td class="class_folderName">Procedemento de selección</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Bases e convocatoria</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class FakeResponse:
    def __init__(self, text: str, url: str):
        self.text = text
        self.url = url

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self, first: str, later: str):
        self.first = first
        self.later = later
        self.headers = {}
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        if url == BOARD_URL:
            return FakeResponse(self.first, url)
        return FakeResponse(self.later, url)


class PolAdapterTests(unittest.TestCase):
    def test_non_urbanism_employment_notice_keeps_source_metadata(self):
        markup = '<table class="AdvertisementBoardListPanel">' + notice_row(
            "f27ec8bd-e0af-48f6-8ca6-319066424aad",
            "Convocatoria de emprego auxiliar",
            "Emprego Público",
            "09/11/2026",
        ) + "</table>"
        rows = parse_notice_rows(markup, BOARD_URL)
        self.assertEqual(len(rows), 1)
        record = rows[0]
        self.assertEqual(record["categoria"], "Emprego Público")
        self.assertEqual(record["procedimiento"], "Procedemento de selección")
        self.assertEqual(record["expediente"], "EXP-1/2026")
        self.assertEqual(record["fecha_publicacion"], "2026-11-09")
        self.assertEqual(record["url"], "https://concellopol.sedelectronica.gal/preview-document/f27ec8bd-e0af-48f6-8ca6-319066424aad")
        self.assertTrue(record["id"].startswith("pol-tablon-"))

    def test_reads_more_results_page_and_preserves_both_notices(self):
        first_row = notice_row("f27ec8bd-e0af-48f6-8ca6-319066424aad", "Bases auxiliar", "Emprego Público", "09/11/2026")
        second_row = notice_row("c3538091-805f-44a7-a326-2769f7bba4a7", "Bando municipal", "Bandos", "10/11/2026")
        first = f'''<table class="AdvertisementBoardListPanel">{first_row}</table>
          <div class="more_results"><button onclick="wicketAjaxGet('?x=page2',null,null)">Máis</button></div>'''
        later = f'''<?xml version="1.0"?><ajax-response>
          <component id="row2"><![CDATA[{second_row}]]></component>
          <component id="pager"><![CDATA[<div class="more_results" id="pager" style="display:none"></div>]]></component>
          </ajax-response>'''
        fake_session = FakeSession(first, later)

        with patch("municipio.adapters.pol.requests.Session", return_value=fake_session), patch(
            "municipio.adapters.pol.time.sleep", return_value=None
        ):
            rows, clicks, truncated = _read_list(fake_session, BOARD_URL, max_clicks=60, delay_s=0)

        self.assertEqual(clicks, 1)
        self.assertFalse(truncated)
        self.assertEqual({row["titulo"] for row in rows}, {"Bases auxiliar", "Bando municipal"})
        self.assertEqual(len({row["id"] for row in rows}), 2)
        self.assertEqual(fake_session.calls[1][1]["headers"]["Wicket-Ajax"], "true")

    def test_invalid_or_missing_publication_date_stays_empty(self):
        row = notice_row("8ec7c21a-49e1-4ad5-9869-3b4b1b20be0f", "Aviso", "Anuncios", "31/02/2026")
        self.assertIsNone(parse_notice_rows(row, BOARD_URL)[0]["fecha_publicacion"])


if __name__ == "__main__":
    unittest.main()
