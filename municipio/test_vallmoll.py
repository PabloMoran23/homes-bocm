"""Deterministic adapter and shared Gestiona pagination contract tests."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from urllib.request import Request

from municipio.adapters.vallmoll import VallmollAyuntamientoAdapter, _deduplicate_union, parse_news_page
from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, date: str, category: str = "Anuncis") -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://vallmoll.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Selecció de personal</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Publicació municipal</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class VallmollTests(unittest.TestCase):
    board = "https://vallmoll.sedelectronica.es/board/"

    def test_non_urbanism_notice_preserves_catalogue_metadata(self):
        page = _row(
            "0d6811e8-32a8-4bfe-bea1-288454f19ef2",
            "Convocatòria de selecció de personal",
            "11/11/2026",
            "Ocupació pública",
        )
        rows = parse_rows(page, self.board)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Ocupació pública")
        self.assertEqual(rows[0]["procedimiento"], "Selecció de personal")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-11")
        self.assertEqual(rows[0]["url"], "https://vallmoll.sedelectronica.es/preview-document/0d6811e8-32a8-4bfe-bea1-288454f19ef2")
        self.assertTrue(rows[0]["id"].startswith("gestiona-"))

    def test_shared_reader_collects_multiple_pages(self):
        first = f'''<table>{_row("00000000-0000-0000-0000-000000000001", "Primer anunci", "01/01/2026")}</table>
          <div><a id="pager" class="more_results" onclick="wicketAjaxGet('../?x=next'"></a></div>'''
        second = (
            '<ajax-response><component id="pager">'
            '&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;'
            '</component><component id="rows">'
            + _row("00000000-0000-0000-0000-000000000002", "Segon anunci", "02/01/2026")
            + '</component></ajax-response>'
        )
        requests: list[str] = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(self.board, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Primer anunci", "Segon anunci"])

    def test_project_and_licence_outputs_stay_empty_without_verified_feeds(self):
        adapter = VallmollAyuntamientoAdapter("vallmoll")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "proyectos.jsonl"
            result = adapter.backfill_proyectos(path)
            self.assertEqual(result["status"], "disabled")
            self.assertEqual(path.read_text(encoding="utf-8"), "")

    def test_news_archive_page_preserves_non_notice_category_and_pager(self):
        page = '''<div class="views-row"><div class="field-name-title"><h2><a href="/noticies/festa">Festa</a></h2></div>
          <div class="field-name-info-news"><b>02/12/2026</b><a class="tag">Cultura</a></div>
          <div class="field-name-body"><div>Activitat municipal.</div></div></div>
          <li class="pager-next"><a title="Vés a la pàgina següent" href="/noticies?page=1">següent</a></li>'''
        rows, next_page = parse_news_page(page, "https://www.vallmoll.cat/noticies")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Cultura")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(rows[0]["descripcion"], "Activitat municipal.")
        self.assertEqual(next_page, "https://www.vallmoll.cat/noticies?page=1")

    def test_union_deduplicates_an_article_mirror_by_expediente_attachment(self):
        board = {
            "id": "gestiona-stable", "fuente_original": "gestiona", "expediente": "441/2026",
            "titulo": "Anunci_exp. 441-2026", "url": "https://vallmoll.sedelectronica.es/preview-document/uuid",
        }
        article = {
            "id": "vallmoll-web-stable", "fuente_original": "https://www.vallmoll.cat/noticies",
            "url": "https://www.vallmoll.cat/noticies/aviso", "titulo": "Exposició pública",
            "fecha_publicacion": "2026-11-17", "adjuntos": [
                "https://www.vallmoll.cat/sites/vallmoll/files/anunci_ai_exp._441-2026.pdf",
            ],
        }
        rows = _deduplicate_union([board, article])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "gestiona-stable")
        self.assertEqual(rows[0]["url_web_municipal"], article["url"])


if __name__ == "__main__":
    unittest.main()
