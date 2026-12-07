import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board
from municipio.adapters.villadiego import parse_planning_csv


UUID1 = "11111111-1111-4111-8111-111111111111"
UUID2 = "22222222-2222-4222-8222-222222222222"


def row(doc_id: str, title: str, description: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">' + description + '</td>'
        '<td class="class_dateFrom">01/02/2026</td>'
        '<a href="/preview-document/' + doc_id + '">documento</a></tr>'
    )


class VilladiegoNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept(self):
        html = row(UUID1, "Convocatoria de empleo público", "Bases para cubrir una plaza")
        records = parse_rows(html, "https://villadiego.sedelectronica.es/board/")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-02-01")
        self.assertEqual(records[0]["url"], f"https://villadiego.sedelectronica.es/preview-document/{UUID1}")

    def test_reader_follows_show_more_and_keeps_both_pages(self):
        first = (
            '<table>' + row(UUID1, "Convocatoria de empleo público", "Bases") + '</table>'
            '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/next?page=1\')">Más</a>'
        )
        second = '<table>' + row(UUID2, "Aprobación de padrón de aguas", "Anuncio tributario") + '</table>'
        responses = iter((first, second))
        requests = []

        def fake_fetch(request: Request) -> str:
            requests.append(request.full_url)
            return next(responses)

        result = read_board(
            "https://villadiego.sedelectronica.es/board/",
            fetch=fake_fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({notice["documento_id"] for notice in result.anuncios}, {UUID1, UUID2})
        self.assertIn("Aprobación de padrón de aguas", {notice["titulo"] for notice in result.anuncios})

    def test_official_planning_csv_selects_villadiego(self):
        content = (
            '"Código\nmun.";Provincia;Municipio;"Tipo de \nplaneam.";'
            '"Año aprobación Plan";"Fecha actualización\nmapa SIUCyL";Enlace_ mapa\n'
            '09426;BURGOS;Villasandino;NUM;2000;01/12/2026;https://idecyl.jcyl.es/siur/index.html?id=09426\n'
            '09427;BURGOS;Villadiego;NUM;2012;01/12/2026;https://idecyl.jcyl.es/siur/index.html?id=09427\n'
        ).encode("cp1252")
        records = parse_planning_csv(content)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["codigo_ine"], "09427")
        self.assertEqual(records[0]["anio_aprobacion"], "2012")
        self.assertIsNone(records[0]["fecha_aprob"])


if __name__ == "__main__":
    unittest.main()
