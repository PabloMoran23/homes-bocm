"""Deterministic parser and pagination checks for Vilanova de Segrià."""
import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://vilanovasegria.eadministracio.cat/board/"


def _row(doc_id: str, title: str, expediente: str, procedure: str, category: str) -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + doc_id + '">' + title + '</a></td>'
        '<td class="class_folderCode">' + expediente + '</td>'
        '<td class="class_folderName">' + procedure + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Publicació de la convocatòria</td>'
        '<td class="class_dateFrom">14/03/2026</td></tr>'
    )


class VilanovaDeSegriaNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        html = _row(
            "b0af7867-efdd-44da-9f6b-427cfe87b37b",
            "Anunci d'Exposició Pública Llista Definitiva de Candidats",
            "89/2025",
            "Actuacions Judicials",
            "Anuncis",
        )
        rows = parse_rows(html, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["expediente"], "89/2025")
        self.assertEqual(rows[0]["procedimiento"], "Actuacions Judicials")
        self.assertEqual(rows[0]["categoria"], "Anuncis")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-14")
        self.assertEqual(
            rows[0]["url"],
            "https://vilanovasegria.eadministracio.cat/preview-document/b0af7867-efdd-44da-9f6b-427cfe87b37b",
        )

    def test_shared_reader_follows_additional_page(self):
        first = (
            '<table><tbody>' + _row("11111111-1111-4111-8111-111111111111", "Contractació", "1/2026", "Contractació", "Anuncis")
            + '</tbody></table><a class="more_results" href="#" onclick="wicketAjaxGet(\'/page-two\')">Més</a>'
        )
        second = '<table><tbody>' + _row(
            "22222222-2222-4222-8222-222222222222", "Borsa de treball", "2/2026", "Recursos Humans", "Anuncis"
        ) + "</tbody></table>"
        requested = []

        def fetch(request):
            requested.append(request.full_url)
            return first if request.full_url == BOARD else second

        result = read_board(BOARD, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Contractació", "Borsa de treball"])
        self.assertEqual(requested, [BOARD, "https://vilanovasegria.eadministracio.cat/page-two"])


if __name__ == "__main__":
    unittest.main()
