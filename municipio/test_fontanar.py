from __future__ import annotations

import unittest

from municipio.adapters.fontanar import parse_pau_register
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, date: str, expediente: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">{expediente}</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_dateFrom">{date}</td>
    <td class="class_description">Aviso municipal</td>
    <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class FontanarAnnouncementsTests(unittest.TestCase):
    def test_reader_keeps_non_urbanism_notice_and_reads_next_page(self):
        first = '''<table><tbody>''' + _row(
            "11111111-1111-4111-8111-111111111111", "Bando de fiestas", "Anuncios", "03/04/2025", "EXP/1"
        ) + '''</tbody></table><a class="more_results" onclick="wicketAjaxGet('/more-one')">Mostrar más</a>'''
        second = '''<table><tbody>''' + _row(
            "22222222-2222-4222-8222-222222222222", "Modificación puntual", "Urbanismo", "04/04/2025", "EXP/2"
        ) + "</tbody></table>"
        pages = iter((first, second))
        result = read_board(
            "https://fontanar.sedelectronica.es/board/", delay_s=0,
            fetch=lambda request: next(pages), sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Bando de fiestas")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["fecha_publicacion"], "2025-04-03")
        self.assertEqual(notice["expediente"], "EXP/1")


class FontanarProjectsTests(unittest.TestCase):
    def test_register_keeps_only_fontanar_and_explicit_registration_date(self):
        document = '''<table><tbody>
        <tr><td><a href="/registros/pau/sector-11">P.A.U. SECTOR 11</a></td><td>Fontanar</td><td>17/11/2006</td></tr>
        <tr><td><a href="/registros/pau/other">P.A.U. OTHER</a></td><td>Yunquera</td><td>01/01/2000</td></tr>
        </tbody></table>'''
        records = parse_pau_register(document)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["fecha_registro"], "2006-11-17")
        self.assertIsNone(records[0]["fecha"])
        self.assertTrue(records[0]["url_documento"].startswith("https://urbanismo.castillalamancha.es/"))


if __name__ == "__main__":
    unittest.main()
