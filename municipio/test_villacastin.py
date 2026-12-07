from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://villacastin.sedelectronica.es/board/"


def row(doc_id: str, title: str, date: str = "") -> str:
    date_cell = f'<td class="class_dateFrom">{date}</td>' if date else ""
    return (
        '<tr><td class="class_name"><a '
        f'href="https://villacastin.sedelectronica.es/preview-document/{doc_id}" '
        f'title="{title}">{title}</a></td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        f'{date_cell}<td class="class_description">Aviso público</td></tr>'
    )


class VillacastinBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        page = '<table>' + row("11111111-1111-4111-8111-111111111111", "Obtención de Certificado Digital", "22/07/2026") + '</table>'
        records = parse_rows(page, BOARD)
        self.assertEqual(len(records), 1)
        rec = records[0]
        self.assertEqual(rec["titulo"], "Obtención de Certificado Digital")
        self.assertEqual(rec["fecha_publicacion"], "2026-07-22")
        self.assertEqual(rec["categoria"], "Anuncios")
        self.assertEqual(rec["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(rec["url"], "https://villacastin.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reader_follows_multiple_pages_and_deduplicates(self):
        first = (
            '<table>' + row("11111111-1111-4111-8111-111111111111", "Aviso municipal") + '</table>'
            '<a class="more_results" onclick="wicketAjaxGet(\'/page-two\')">Más publicaciones</a>'
        )
        second = (
            '<table>'
            + row("11111111-1111-4111-8111-111111111111", "Aviso municipal")
            + row("22222222-2222-4222-8222-222222222222", "Aviso general")
            + '</table>'
        )
        requests = []

        def fake_fetch(request):
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, delay_s=0, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Aviso municipal", "Aviso general"])


if __name__ == "__main__":
    unittest.main()
