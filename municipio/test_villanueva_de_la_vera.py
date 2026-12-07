"""Deterministic tests for the Villanueva de la Vera notice adapter."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.villanueva_de_la_vera import VillanuevaDeLaVeraAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://villanuevadelavera.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">12/2026</td><td class="class_folderName">Procedimiento Genérico</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">04/12/2026</td></tr>'''


class VillanuevaDeLaVeraAdapterTests(unittest.TestCase):
    def test_adapter_delegates_to_shared_reader(self):
        adapter = VillanuevaDeLaVeraAdapter(
            "villanueva-de-la-vera", {"request_delay_s": 0},
            "https://villanuevadelavera.sedelectronica.es",
        )
        self.assertTrue(callable(adapter.read_anuncios))

    def test_non_urbanism_notice_is_preserved(self):
        page = _row("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "LISTA DE ADMITIDOS", "Empleo")
        result = read_board(
            "https://villanuevadelavera.sedelectronica.es/board/",
            fetch=lambda request: page,
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["titulo"], "LISTA DE ADMITIDOS")
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo")

    def test_pagination_collects_rows_from_later_page(self):
        first = (_row("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "LISTA DE ADMITIDOS", "Empleo") +
                 '''<div class="more_results" id="pager"><button onclick="wicketAjaxGet('../?page=2')">Mostrar más</button></div>''')
        second = "<ajax-response>" + _row(
            "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", "ORDENANZA MUNICIPAL", "Ordenanzas y reglamentos"
        ) + "</ajax-response>"
        requested = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(
            "https://villanuevadelavera.sedelectronica.es/board/",
            fetch=fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["LISTA DE ADMITIDOS", "ORDENANZA MUNICIPAL"])


if __name__ == "__main__":
    unittest.main()
