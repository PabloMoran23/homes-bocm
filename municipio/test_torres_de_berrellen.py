"""Deterministic tests for the municipal planning and announcements readers."""
import unittest
from urllib.request import Request

from municipio.adapters.torres_de_berrellen import parse_planning_inventory
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP/1</td>'
        '<td class="class_folderName">Procedimiento común</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">Aviso municipal</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class TorresDeBerrellenTests(unittest.TestCase):
    def test_planning_inventory_keeps_official_current_document(self):
        page = '<a href="/wp-content/uploads/2020/03/pgou.pdf">Plan General de Ordenación Urbana</a>'
        rows = parse_planning_inventory(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["codigo_ine"], "50262")
        self.assertTrue(rows[0]["url"].startswith("https://torresdeberrellen.net/"))
        self.assertNotIn("fecha", rows[0])

    def test_non_urbanism_notice_is_preserved(self):
        doc_id = "00000000-0000-0000-0000-000000000001"
        page = '<table>' + _row(doc_id, "Padrón fiscal de la tasa de comedor", "05/06/2026") + '</table>'
        result = read_board("https://torresdeberrellen.sedelectronica.es/board/", fetch=lambda _: page)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Padrón fiscal de la tasa de comedor")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["fecha_publicacion"], "2026-06-05")
        self.assertFalse(result.truncated)

    def test_reader_follows_show_more_and_deduplicates(self):
        doc1 = "00000000-0000-0000-0000-000000000001"
        doc2 = "00000000-0000-0000-0000-000000000002"
        first = (
            '<table>' + _row(doc1, "Edicto cultural", "05/06/2026") + '</table>'
            '<a class="more_results" id="more1" onclick="wicketAjaxGet(\'/next-1\')">Mostrar más</a>'
        )
        second = (
            '<table>' + _row(doc1, "Edicto cultural", "05/06/2026")
            + _row(doc2, "Convocatoria de empleo", "06/06/2026") + '</table>'
        )
        seen: list[str] = []

        def fake_fetch(request: Request) -> str:
            seen.append(request.full_url)
            return first if len(seen) == 1 else second

        result = read_board(
            "https://torresdeberrellen.sedelectronica.es/board/",
            fetch=fake_fetch,
            delay_s=0,
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(seen), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-06-06")


if __name__ == "__main__":
    unittest.main()
