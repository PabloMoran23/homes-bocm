from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from municipio.adapters.carballeda_de_avia import CarballedaDeAviaAdapter, parse_wp_post
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_description">aviso</td>'
        '<a href="/preview-document/' + doc_id + '"></a></tr>'
    )


class CarballedaDeAviaTests(unittest.TestCase):
    def test_planning_record_has_source_and_documented_date(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "proyectos.jsonl"
            result = CarballedaDeAviaAdapter("carballeda-de-avia").backfill_proyectos(path)
            row = __import__("json").loads(path.read_text(encoding="utf-8"))
        self.assertEqual(result["count"], 1)
        self.assertEqual(row["fecha_aprob"], "2003-03-21")
        self.assertIn("xunta.gal", row["url"])

    def test_municipal_archive_parser_keeps_non_urbanism_post(self):
        row = parse_wp_post({
            "id": 88,
            "link": "https://carballedadeavia.com/bando-reunion/",
            "date": "2026-11-03T09:30:00",
            "title": {"rendered": "BANDO reunión"},
            "content": {"rendered": "<p>Convocatoria veciñal</p><a href='https://carballedadeavia.com/wp-content/a.pdf'>Bases</a>"},
        })
        self.assertEqual(row["id"], "carballeda-de-avia-web-88")
        self.assertEqual(row["fecha_publicacion"], "2026-11-03")
        self.assertEqual(row["categoria"], "Anuncios")
        self.assertEqual(row["adjuntos"][0]["url"], "https://carballedadeavia.com/wp-content/a.pdf")

    def test_shared_gestione_reader_follows_next_page(self):
        board = "https://carballedadeavia.sedelectronica.es/board/"
        first = (
            '<table>' + _row("11111111-1111-4111-8111-111111111111", "Aviso municipal")
            + '</table><div id="pager"><a class="more_results" '
            'href="javascript:wicketAjaxGet(\'/board/page2\')">Más</a></div>'
        )
        second = '<table>' + _row("22222222-2222-4222-8222-222222222222", "Bando") + '</table>'
        calls = []

        def fake_fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(board, delay_s=0, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()
