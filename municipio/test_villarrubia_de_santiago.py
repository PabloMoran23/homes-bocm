"""Deterministic tests for Villarrubia de Santiago's Gestiona capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.villarrubia_de_santiago import VillarrubiaDeSantiagoAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<table><tbody><tr>
      <td class="class_name"><a href="https://villarrubiadesantiago.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento público</td>
      <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
      <td class="class_dateFrom"><span>{date}</span></td></tr></tbody></table>'''


class VillarrubiaGestionaTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_official_metadata(self):
        html = _row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Empleo Público", "04/12/2026")
        adapter = VillarrubiaDeSantiagoAdapter("villarrubia-de-santiago")
        # The shared parser is the production parser used by the shared reader.
        from municipio.gestiona_board import parse_rows
        result = parse_rows(html, "https://villarrubiadesantiago.sedelectronica.es/board/")
        self.assertEqual(len(result), 1)
        notice = result[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo")
        self.assertEqual(notice["categoria"], "Empleo Público")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-04")
        self.assertTrue(notice["url"].startswith("https://"))
        self.assertEqual(adapter.slug, "villarrubia-de-santiago")

    def test_reads_all_pages_without_filtering_categories(self):
        first = _row("00000000-0000-0000-0000-000000000001", "Aviso municipal", "Anuncios", "03/12/2026") + '''
          <div id="pager"><a class="more_results" onclick="wicketAjaxGet('/next')">Mostrar más</a></div>'''
        second = _row("00000000-0000-0000-0000-000000000002", "Acta plenaria", "Órganos de gobierno", "02/12/2026")
        pages = [first, second]

        def fake_fetch(request: Request) -> str:
            return pages.pop(0)

        result = read_board(
            "https://villarrubiadesantiago.sedelectronica.es/board/",
            fetch=fake_fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([r["categoria"] for r in result.anuncios], ["Anuncios", "Órganos de gobierno"])


if __name__ == "__main__":
    unittest.main()
