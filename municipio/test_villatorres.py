"""Deterministic tests for Villatorres' Gestiona board configuration."""

import unittest
from urllib.request import Request
from unittest.mock import patch

from municipio.adapters import villatorres
from municipio.adapters.villatorres import VillatorresAyuntamientoAdapter
from municipio.gestiona_board import read_board


BOARD = "https://villatorres.sedelectronica.es/board/"


def row(doc_id: str, title: str, expediente: str, procedure: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="/board/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">{expediente}</td><td class="class_folderName">{procedure}</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">{date}</td></tr>'''


def first_page() -> str:
    return '<table>' + row(
        "11111111-1111-4111-8111-111111111111",
        "Convocatoria de empleo público",
        "22/2026",
        "Selección de personal",
        "Empleo",
        "03/02/2026",
    ) + '''</table><a class="more_results" href="#" onclick="wicketAjaxGet('/next-1')">Mostrar más</a>'''


def second_page() -> str:
    return '<ajax-response>' + row(
        "22222222-2222-4222-8222-222222222222",
        "Aprobación inicial del presupuesto municipal",
        "18/2026",
        "Información pública",
        "Hacienda",
        "04/02/2026",
    ) + '</ajax-response>'


class VillatorresAdapterTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notice(self) -> None:
        requested: list[str] = []

        def fake_fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first_page() if len(requested) == 1 else second_page()

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _delay: None)

        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-02-03")
        self.assertEqual(result.anuncios[1]["titulo"], "Aprobación inicial del presupuesto municipal")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-02-04")

    def test_adapter_uses_shared_board_reader(self) -> None:
        adapter = VillatorresAyuntamientoAdapter("villatorres", base_url=BOARD)
        expected = object()
        with patch.object(villatorres, "read_board", return_value=expected) as reader:
            self.assertIs(adapter.read_anuncios(BOARD), expected)
        reader.assert_called_once_with(BOARD, delay_s=0)


if __name__ == "__main__":
    unittest.main()
