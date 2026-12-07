from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.vilardevos import (
    VilardevosAyuntamientoAdapter,
    _board_rows,
    _date,
)


def _row(doc_id: str, title: str, category: str, published: str) -> str:
    return f'''
    <tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-7/2026</td>
      <td class="class_folderName">Procedemento xenérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Detalle íntegro do aviso</td>
      <td class="class_dateFrom">{published}</td>
    </tr>'''


class _Response:
    def __init__(self, url: str, text: str):
        self.url = url
        self.text = text

    def raise_for_status(self):
        return None


class _Session:
    def __init__(self, pages: dict[str, str]):
        self.pages = pages
        self.headers = {}
        self.visited = []

    def get(self, url: str, timeout: int):
        self.visited.append(url)
        if url not in self.pages:
            raise AssertionError(f"Unexpected request: {url}")
        return _Response(url, self.pages[url])


class VilardevosNoticeReaderTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_original_catalog_fields(self):
        page = '<table class="AdvertisementBoardListPanel">' + _row(
            "12345678-1234-1234-1234-123456789012",
            "BANDO CULTURAL",
            "Bandos",
            "05/10/2026",
        ) + "</table>"
        [notice] = _board_rows(page, "https://vilardevos.sedelectronica.gal/board")
        self.assertEqual(notice["titulo"], "BANDO CULTURAL")
        self.assertEqual(notice["categoria"], "Bandos")
        self.assertEqual(notice["procedimiento"], "Procedemento xenérico")
        self.assertEqual(notice["descripcion"], "Detalle íntegro do aviso")
        self.assertEqual(notice["expediente"], "EXP-7/2026")
        self.assertEqual(notice["fecha_publicacion"], "2026-10-05")
        self.assertEqual(
            notice["url"],
            "https://vilardevos.sedelectronica.gal/preview-document/12345678-1234-1234-1234-123456789012",
        )
        self.assertTrue(notice["id"].startswith("vilardevos-"))

    def test_reader_follows_multiple_list_pages_and_deduplicates(self):
        first = "https://vilardevos.sedelectronica.gal/board"
        second = "https://vilardevos.sedelectronica.gal/board?page=2"
        id1 = "12345678-1234-1234-1234-123456789012"
        id2 = "22345678-1234-1234-1234-123456789012"
        page1 = (
            '<table class="AdvertisementBoardListPanel">'
            + _row(id1, "AVISO CULTURAL", "Anuncios", "05/10/2026")
            + f'</table><a rel="next" href="{second}">Seguinte</a>'
        )
        page2 = (
            '<table class="AdvertisementBoardListPanel">'
            + _row(id1, "AVISO CULTURAL", "Anuncios", "05/10/2026")
            + _row(id2, "BANDO", "Bandos", "06/10/2026")
            + "</table>"
        )
        preview1 = f"https://vilardevos.sedelectronica.gal/preview-document/{id1}"
        preview2 = f"https://vilardevos.sedelectronica.gal/preview-document/{id2}"
        session = _Session(
            {first: page1, second: page2, preview1: "<html></html>", preview2: "<html></html>"}
        )
        with patch("municipio.adapters.vilardevos.requests.Session", return_value=session):
            result = VilardevosAyuntamientoAdapter("vilardevos").read_anuncios(first)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-10-06")
        self.assertIn(second, session.visited)

    def test_date_parser_does_not_invent_invalid_dates(self):
        self.assertIsNone(_date("31/02/2026"))
        self.assertIsNone(_date(None))


if __name__ == "__main__":
    unittest.main()
