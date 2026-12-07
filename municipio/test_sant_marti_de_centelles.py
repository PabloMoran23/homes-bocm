import unittest

from municipio.adapters.sant_marti_de_centelles import (
    MUNICIPALITY,
    SantMartiDeCentellesAdapter,
    parse_planning_payload,
)
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str = "Anuncis") -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + doc_id + '">' + title + '</a></td>'
        '<td class="class_folderCode">EXP/1</td><td class="class_folderName">General</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">01/12/2026</td></tr>'
    )


class NoticeBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_included(self):
        board = (
            "<table><tr><th>Documento</th></tr>"
            + _row("11111111-1111-4111-8111-111111111111", "Convocatòria de personal", "Recursos Humans")
            + "</table>"
        )
        from municipio.gestiona_board import parse_rows

        rows = parse_rows(board, "https://santmartidecentelles.eadministracio.cat/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Recursos Humans")
        self.assertEqual(rows[0]["titulo"], "Convocatòria de personal")

    def test_reader_follows_more_pages_and_deduplicates(self):
        board_url = "https://santmartidecentelles.eadministracio.cat/board/"
        first = (
            '<table>' + _row("11111111-1111-4111-8111-111111111111", "Convocatòria") + "</table>"
            + "<div class=\"more_results\" id=\"pager\"><button onclick=\"wicketAjaxGet('/next',null,null)\">Veure més</button></div>"
        )
        second = '<table>' + _row("22222222-2222-4222-8222-222222222222", "Edicte") + "</table>"

        def fetch(request):
            return first if request.full_url == board_url else second

        result = read_board(board_url, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Convocatòria", "Edicte"})


class PlanningFeedTests(unittest.TestCase):
    def test_planning_inventory_is_scoped_to_municipality_and_dates_are_explicit(self):
        payload = {"llistat": [
            {"codi": "123", "municipi": MUNICIPALITY, "tema": "Normes subsidiàries", "instrumentca": "Normes", "data": "2003-11-11 00:00:00.0", "dataPublicacio": "2003-11-11 00:00:00.0"},
            {"codi": "999", "municipi": "Centelles", "tema": "Other", "instrumentca": "Pla", "dataPublicacio": None},
        ]}
        rows = parse_planning_payload(payload)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha"], "2003-11-11")
        self.assertEqual(rows[0]["fecha_publicacion"], "2003-11-11")
        self.assertEqual(rows[0]["codigo_ine"], "08224")


if __name__ == "__main__":
    unittest.main()
