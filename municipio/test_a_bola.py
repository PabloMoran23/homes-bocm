"""Deterministic tests for A Bola's shared Gestiona notice reader."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.a_bola import ABolaAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, expediente: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">{expediente}</td>
      <td class="class_folderName">Procedemento Xenérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Publicación municipal</td>
      <td class="class_dateFrom">02/12/2026</td>
    </tr>'''


class ABolaBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_across_pages(self):
        first = '''<table>''' + _row(
            "00000000-0000-0000-0000-000000000001",
            "Anuncio de aprobación inicial do orzamento",
            "Anuncios",
            "12/2026",
        ) + '''</table><a class="more_results" href="#" onclick="wicketAjaxGet('/next-page')">Mostrar máis</a>'''
        second = "<table>" + _row(
            "00000000-0000-0000-0000-000000000002",
            "Bando sobre servizo municipal",
            "Bandos",
            "13/2026",
        ) + "</table>"
        responses = iter((first, second))
        requests: list[Request] = []

        def fake_fetch(request: Request) -> str:
            requests.append(request)
            return next(responses)

        result = read_board(
            "https://abola.sedelectronica.gal/board/",
            delay_s=0,
            fetch=fake_fetch,
            sleep=lambda _: None,
        )

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        budget_notice = result.anuncios[0]
        self.assertEqual(budget_notice["titulo"], "Anuncio de aprobación inicial do orzamento")
        self.assertEqual(budget_notice["categoria"], "Anuncios")
        self.assertEqual(budget_notice["fecha_publicacion"], "2026-12-02")
        self.assertTrue(budget_notice["id"].startswith("gestiona-"))

    def test_adapter_delegates_to_shared_reader(self):
        adapter = ABolaAyuntamientoAdapter("a-bola", {"request_delay_s": 0})
        self.assertTrue(callable(adapter.read_anuncios))


if __name__ == "__main__":
    unittest.main()
