from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.lumbier import LumbierAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(document_id: str, title: str, description: str = "") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Información pública</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">' + description + '</td>'
        '<td class="class_dateFrom">05/11/2026</td>'
        '<td><a href="/preview-document/' + document_id + '">Ver</a></td></tr>'
    )


class LumbierAdapterTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notice(self):
        first = (
            '<table><tbody>' + _row(
                "11111111-1111-1111-1111-111111111111",
                "Convocatoria de empleo público",
                "Bases para cubrir una plaza de auxiliar administrativo.",
            ) + '</tbody></table>'
            '<a id="pager" class="more_results" href="#" '
            'onclick="wicketAjaxGet(\'/board?x=next\')">Mostrar más</a>'
        )
        second = '<ajax-response><component id="results"><![CDATA[' + _row(
            "22222222-2222-2222-2222-222222222222",
            "Anuncio de información pública",
        ) + ']]></component></ajax-response>'
        responses = iter((first, second))
        visited: list[str] = []

        def fetch(request: Request) -> str:
            visited.append(request.full_url)
            return next(responses)

        result = read_board(
            LumbierAyuntamientoAdapter.BOARD_URL,
            fetch=fetch,
            delay_s=0,
            sleep=lambda _: None,
        )

        self.assertEqual(len(visited), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        job = result.anuncios[0]
        self.assertEqual(job["titulo"], "Convocatoria de empleo público")
        self.assertEqual(job["fecha_publicacion"], "2026-11-05")
        self.assertEqual(job["procedimiento"], "Información pública")
        self.assertEqual(job["url"], "https://lumbier.sedelectronica.es/preview-document/11111111-1111-1111-1111-111111111111")

    def test_adapter_delegates_to_shared_reader(self):
        adapter = LumbierAyuntamientoAdapter("lumbier")
        self.assertEqual(adapter.read_anuncios.__name__, "read_anuncios")
        self.assertEqual(adapter.describe()["slug"], "lumbier")


if __name__ == "__main__":
    unittest.main()
