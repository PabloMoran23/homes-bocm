"""Deterministic regression tests for the Peñaflor eTablón reader."""
from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters import penaflor


def _row(reference: int, title: str, category: str = "ALCALDIA") -> str:
    pdf = f"/tablon-1.0/servlet/obtenerAnuncio?idAnuncio=edict-{reference}"
    cells = [
        "41074", str(reference), category, pdf, "", title,
        "Alcaldía", "05/12/2026 10:30:00", "C", f"permanent-{reference}",
        "31/12/2026", "",
    ]
    return "<tr>" + "".join(f'<td class="hidden">{cell}</td>' for cell in cells) + "</tr>"


def _page(references: range, *, page: int, total: int, next_href: str | None = None) -> str:
    rows = "".join(_row(i, f"Public notice {i}") for i in references)
    pager = f'<a href="{next_href}" title="Go to page {page + 1}">{page + 1}</a>' if next_href else ""
    return (
        '<table id="row"><tbody>' + rows + '</tbody></table>'
        f'<div class="labelControl">Registros: {total}, mostrando página {page}</div>'
        + pager
    )


class _Response:
    def __init__(self, text: str):
        self.text = text
        self.apparent_encoding = "utf-8"
        self.encoding = None

    def raise_for_status(self):
        return None


class _Session:
    def __init__(self):
        self.headers = {}
        self.urls = []

    def get(self, url: str, timeout: int):
        self.urls.append(url)
        if len(self.urls) == 1:
            return _Response(_page(range(1, 11), page=1, total=11, next_href="/tablon-1.0/listado?d-16544-p=2"))
        return _Response(_page(range(11, 12), page=2, total=11))


class _BrokenSecondPageSession(_Session):
    def get(self, url: str, timeout: int):
        self.urls.append(url)
        if len(self.urls) == 1:
            return _Response(_page(range(1, 11), page=1, total=11, next_href="/tablon-1.0/listado?d-16544-p=2"))
        raise penaflor.requests.RequestException("simulated second-page outage")


class PenaflorBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notice(self):
        session = _Session()
        with patch.object(penaflor.requests, "Session", return_value=session):
            result = penaflor.PenaflorAyuntamientoAdapter("penaflor").read_anuncios(penaflor.BOARD_URL)

        self.assertEqual(len(result.anuncios), 11)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(session.urls), 2)
        self.assertEqual(result.anuncios[0]["categoria"], "ALCALDIA")
        self.assertEqual(result.anuncios[0]["titulo"], "Public notice 1")
        self.assertTrue(result.anuncios[0]["url"].endswith("edict-1"))

    def test_parses_explicit_dates_and_stable_source_id(self):
        page = '<table id="row"><tbody>' + _row(42, "Anuncio expediente n.º EXP-42") + '</tbody></table><div class="labelControl">Registros: 1</div>'
        rows, next_url, total = penaflor.parse_board_page(page, penaflor.BOARD_URL)
        self.assertIsNone(next_url)
        self.assertEqual(total, 1)
        self.assertEqual(rows[0]["id"], "penaflor-edict-41074-42")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-05")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-31")
        self.assertEqual(rows[0]["expediente"], "EXP-42")

    def test_intermediate_page_failure_returns_partial_rows_as_truncated(self):
        session = _BrokenSecondPageSession()
        with patch.object(penaflor.requests, "Session", return_value=session):
            result = penaflor.PenaflorAyuntamientoAdapter("penaflor").read_anuncios(penaflor.BOARD_URL)
        self.assertEqual(len(result.anuncios), 10)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
