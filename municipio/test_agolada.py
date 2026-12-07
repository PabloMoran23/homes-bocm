from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.agolada import AgoladaAyuntamientoAdapter, parse_board_page


def _row(doc_id: str, title: str, category: str, procedure: str, day: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode">12/2026</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{title} details</td>
      <td class="class_dateFrom">{day}</td>
    </tr>'''


class AgoladaAdapterTests(unittest.TestCase):
    def test_extracts_non_urbanism_notice_and_original_metadata(self):
        page = '<table>' + _row(
            "12345678-1234-1234-1234-123456789012",
            "Aprobación padrón fiscal",
            "Orzamento",
            "Servizos Sociais",
            "04/12/2026",
        ) + "</table>"
        records, next_url = parse_board_page("https://agolada.sedelectronica.gal/board/", page)
        self.assertIsNone(next_url)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["categoria"], "Orzamento")
        self.assertEqual(records[0]["procedimiento"], "Servizos Sociais")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(records[0]["url"], "https://agolada.sedelectronica.gal/preview-document/12345678-1234-1234-1234-123456789012")

    def test_follows_pages_and_deduplicates_notices(self):
        base = "https://agolada.sedelectronica.gal/board/"
        second = "https://agolada.sedelectronica.gal/board/?page=2"
        page1 = "<table>" + _row("12345678-1234-1234-1234-123456789012", "Aviso municipal", "Anuncios", "Secretaría", "01/12/2026") + "</table><a rel='next' href='?page=2'>Seguinte</a>"
        page2 = "<table>" + _row("22345678-1234-1234-1234-123456789012", "Nova exposición pública", "Anuncios", "Urbanismo", "02/12/2026") + "</table>"
        responses = {base: page1, second: page2}
        adapter = AgoladaAyuntamientoAdapter("agolada")

        class FakeResponse:
            headers = type("Headers", (), {"get_content_charset": lambda self: "utf-8"})()
            def __init__(self, content): self.content = content
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self, size): return self.content.encode()

        class FakeOpener:
            def open(self, request, timeout): return FakeResponse(responses[request.full_url])

        with patch("municipio.adapters.agolada.build_opener", return_value=FakeOpener()):
            result = adapter.read_anuncios(base)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["titulo"], "Nova exposición pública")

    def test_planning_output_has_no_invented_coordinates_or_dates(self):
        record = AgoladaAyuntamientoAdapter._planning_records()[0]
        self.assertEqual(record["codigo_ine"], "36020")
        self.assertIsNone(record["lat"])
        self.assertIsNone(record["lon"])
        self.assertIsNone(record["fecha_aprob"])
        self.assertTrue(record["url_documento"].startswith("https://"))


if __name__ == "__main__":
    unittest.main()
