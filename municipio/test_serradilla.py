from __future__ import annotations

import unittest
from datetime import date
from unittest.mock import patch

from municipio.adapters.serradilla import (
    ARCHIVE_URL,
    SerradillaAyuntamientoAdapter,
    parse_archive_detail,
    parse_archive_listing,
)
from municipio.gestiona_board import BoardResult


def _entry(number: int, title: str) -> str:
    return (
        '<div class="card"><a href="/tablon-de-anuncios/-/asset_publisher/x/'
        f'content/id/{number}">{title}</a></div>'
    )


class SerradillaArchiveTests(unittest.TestCase):
    def test_listing_keeps_every_record_and_deduplicates_link(self):
        html = _entry(11, "Bases de empleo") + _entry(12, "Corte de agua") + _entry(11, "Duplicado")
        rows = parse_archive_listing(html)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["title"], "Bases de empleo")
        self.assertTrue(rows[1]["url"].startswith("https://www.serradilla.es/"))

    def test_detail_extracts_documented_date_bop_id_and_attachment(self):
        html = '''<div class="asset-full-content"><h2>BOP-2026-1234 - Corte de agua</h2>
          <p>29 noviembre 2026</p><p>Información del servicio municipal.</p>
          <a href="https://bop.dip-caceres.es/bop/services/anuncios/contenidoPdfIdAnuncio?csv=BOP-2026-1234">BOP</a>
          </div>'''
        row = parse_archive_detail(html, ARCHIVE_URL + "item")
        self.assertEqual(row["id"], "serradilla-bop-2026-1234")
        self.assertEqual(row["titulo"], "BOP-2026-1234 - Corte de agua")
        self.assertEqual(row["fecha_publicacion"], "2026-11-29")
        self.assertEqual(row["adjuntos"][0]["url"].split("?")[0],
                         "https://bop.dip-caceres.es/bop/services/anuncios/contenidoPdfIdAnuncio")

    def test_date_search_splits_capped_result_and_reads_non_urbanism_notice(self):
        adapter = SerradillaAyuntamientoAdapter("serradilla")
        calls = []

        def fake_fetch(url, params=None):
            calls.append(url)
            if params is not None:
                # The unsplit 1900–2026 query is capped at two entries. Its
                # two subranges each expose one entry, proving both pages read.
                if params["p_r_p_startDate"] == "01/01/1900":
                    if params["p_r_p_endDate"] == "06/12/2026":
                        return _entry(1930, "Convocatoria de empleo") + _entry(1990, "Corte de agua")
                    return _entry(1930, "Convocatoria de empleo")
                return _entry(1990, "Corte de agua")
            year = "1930" if "1930" in url else "1990"
            title = "Convocatoria de empleo" if year == "1930" else "Corte de agua"
            return (f'<div class="asset-full-content"><h2>BOP-{year}-7 - {title}</h2>'
                    f'<p>2 enero {year}</p><a href="https://example.test/{year}.pdf">PDF</a></div>')

        # A low cap makes pagination deterministic and small for this unit test.
        with patch("municipio.adapters.serradilla.MAX_RESULTS", 2):
            records, truncated = adapter._archive_records(date(2026, 12, 6), fake_fetch)
        self.assertFalse(truncated)
        self.assertEqual(len(records), 2)
        self.assertEqual({row["titulo"] for row in records}, {"BOP-1930-7 - Convocatoria de empleo",
                                                               "BOP-1990-7 - Corte de agua"})
        self.assertEqual(adapter.archive_pages_visited, 5)
        self.assertEqual(len(calls), 5)

    def test_read_anuncios_unions_board_and_archive_without_subject_filter(self):
        adapter = SerradillaAyuntamientoAdapter("serradilla")
        board_row = {"id": "gestiona-x", "titulo": "Aviso sobre agua", "fecha_publicacion": "2026-11-29"}
        archive_row = {"id": "serradilla-bop-2026-2", "titulo": "Corte de agua", "fecha_publicacion": "2026-11-30"}
        with patch("municipio.adapters.serradilla.read_board", return_value=BoardResult(
                board_url="https://serradilla.sedelectronica.es/board/", anuncios=[board_row], clicks=1,
                truncated=False)), patch.object(adapter, "_archive_records", return_value=([archive_row], False)):
            result = adapter.read_anuncios("https://serradilla.sedelectronica.es/board/")
        self.assertEqual({row["id"] for row in result.anuncios}, {"gestiona-x", "serradilla-bop-2026-2"})
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)


if __name__ == "__main__":
    unittest.main()
