"""Regression tests for the Juneda Gestiona notice board."""

import unittest

from municipio.gestiona_board import read_board


BOARD = "https://juneda.eadministracio.cat/board/"


def row(doc_id: str, title: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-1</td>
    <td class="class_folderName">Anuncis municipals</td>
    <td class="class_boardCategory">Anuncis</td>
    <td class="class_description">Publicació municipal</td>
    <td class="class_dateFrom">02/12/2026</td>
    <td><a href="/preview-document/{doc_id}">Document</a></td></tr>'''


class JunedaBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notices(self):
        first = f'''<html><table class="board">{row(
            "11111111-1111-4111-8111-111111111111", "Avis de tall de subministrament d'aigua"
        )}</table><a class="more_results" href="#" onclick="wicketAjaxGet('/board/more?x=1')">Mostrar més</a></html>'''
        second = f'''<html><table class="board">{row(
            "22222222-2222-4222-8222-222222222222", "Aprovació inicial del POUM"
        )}</table></html>'''
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        by_title = {item["titulo"]: item for item in result.anuncios}
        notice = by_title["Avis de tall de subministrament d'aigua"]
        self.assertEqual(notice["fecha_publicacion"], "2026-12-02")
        self.assertEqual(notice["expediente"], "EXP-1")
        self.assertEqual(notice["procedimiento"], "Anuncis municipals")
        self.assertTrue(notice["id"].startswith("gestiona-"))


if __name__ == "__main__":
    unittest.main()
