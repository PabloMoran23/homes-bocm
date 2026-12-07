from __future__ import annotations

import unittest

from municipio.adapters.iguena import IguenaAyuntamientoAdapter
from municipio.gestiona_board import read_board


BOARD = "https://iguena.sedelectronica.es/board/"


def _row(document_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://iguena.sedelectronica.es/preview-document/{document_id}">{title}</a></td>
    <td class="class_folderCode">EXP/1</td><td class="class_folderName">Procedimiento Genérico</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class IguenaAdapterTests(unittest.TestCase):
    def test_adapter_can_be_loaded_for_shared_board_capture(self):
        adapter = IguenaAyuntamientoAdapter("iguena", base_url="https://iguena.sedelectronica.es")
        self.assertEqual(adapter.slug, "iguena")
        self.assertEqual(adapter.base_url, "https://iguena.sedelectronica.es")

    def test_reads_non_urbanism_notice_across_pages(self):
        employment = _row(
            "11111111-1111-4111-8111-111111111111",
            "Lista provisional de admitidos",
            "Empleo Público",
            "04/12/2026",
        )
        first = f'''<table><tbody>{_row(
            "00000000-0000-4000-8000-000000000001", "Convocatoria de pleno", "Órganos de gobierno", "03/12/2026"
        )}</tbody></table><div class="more_results"><a onclick="wicketAjaxGet('/next')">Mostrar más</a></div>'''
        second = "<ajax-response><component id=\"board\">" + employment.replace("<", "&lt;").replace(
            ">", "&gt;"
        ) + "</component></ajax-response>"
        requests = []

        def fetch(request):
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(result.board_url, BOARD)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        by_title = {item["titulo"]: item for item in result.anuncios}
        employment_notice = by_title["Lista provisional de admitidos"]
        self.assertEqual(employment_notice["categoria"], "Empleo Público")
        self.assertEqual(employment_notice["fecha_publicacion"], "2026-12-04")
        self.assertEqual(
            employment_notice["url"],
            "https://iguena.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111",
        )
        self.assertEqual(requests[0], BOARD)
        self.assertTrue(requests[1].endswith("/next"))


if __name__ == "__main__":
    unittest.main()
