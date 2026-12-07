"""Deterministic tests for Arcas announcement capture configuration."""
from __future__ import annotations

import unittest

from municipio.adapters.arcas import ArcasAyuntamientoAdapter
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://arcas.sedelectronica.es/board/"


def row(doc_id: str, title: str, date: str = "02/12/2026") -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://arcas.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EX-1/2026</td>
      <td class="class_folderName">Procedimiento municipal</td>
      <td class="class_boardCategory">Anuncios</td>
      <td class="class_description">Descripción de {title}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class ArcasAnnouncementsTest(unittest.TestCase):
    def test_captures_non_urbanism_notice_and_source_metadata(self):
        html = row(
            "225c26a7-cda2-473e-a2d9-df31af651de9",
            "Anuncio de licitación del servicio municipal",
        )
        records = parse_rows(html, BOARD)
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record["titulo"], "Anuncio de licitación del servicio municipal")
        self.assertEqual(record["categoria"], "Anuncios")
        self.assertEqual(record["procedimiento"], "Procedimiento municipal")
        self.assertEqual(record["expediente"], "EX-1/2026")
        self.assertEqual(record["fecha_publicacion"], "2026-12-02")
        self.assertTrue(record["url"].startswith("https://arcas.sedelectronica.es/preview-document/"))

    def test_reads_all_pages_from_gestiona_more_results(self):
        first_id = "225c26a7-cda2-473e-a2d9-df31af651de9"
        second_id = "e077ca76-6c00-4654-981b-154c81e83425"
        first = row(first_id, "Aviso municipal") + '''
          <a class="more_results" onclick="wicketAjaxGet('../?x=next')">Más</a>'''
        second = '<ajax-response>' + row(second_id, "Convocatoria de empleo") + '</ajax-response>'
        calls = []

        def fake_fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(
            {item["titulo"] for item in result.anuncios},
            {"Aviso municipal", "Convocatoria de empleo"},
        )

    def test_adapter_delegates_to_shared_reader(self):
        adapter = ArcasAyuntamientoAdapter("arcas", base_url="https://arcas.sedelectronica.es")
        self.assertEqual(adapter.base_url, "https://arcas.sedelectronica.es")


if __name__ == "__main__":
    unittest.main()
