import unittest
from urllib.request import Request

from municipio.adapters.cualedro import parse_plan_rows
from municipio.gestiona_board import parse_rows, read_board


def _row(document_id: str, title: str, day: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">12/2026</td>'
        '<td class="class_folderName">Procedemento Xenérico</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">' + title + '</td>'
        '<td class="class_dateFrom">' + day + '/11/2026</td>'
        '<td><a href="/preview-document/' + document_id + '">Documento</a></td></tr>'
    )


class CualedroBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_captured(self):
        notice_id = "bcfd1337-8efe-44dc-9c36-7a405e267dc0"
        html = _row(notice_id, "Aprobación do padrón de auga do 3º trimestre de 2026", "24")
        rows = parse_rows(html, "https://cualedro.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["documento_id"], notice_id)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-24")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertIn("/preview-document/", rows[0]["url"])

    def test_reader_follows_all_pages(self):
        board = "https://cualedro.sedelectronica.es/board/"
        page1 = (
            '<table class="AdvertisementBoardListPanel">' +
            _row("11111111-1111-4111-8111-111111111111", "Aviso municipal", "20") +
            '</table><a class="more_results" id="more" href="#" '
            'onclick="wicketAjaxGet(\'/board/page2\')">Mostrar más</a>'
        )
        page2 = (
            '<table class="AdvertisementBoardListPanel">' +
            _row("22222222-2222-4222-8222-222222222222", "Edicto", "21") +
            '</table>'
        )
        seen = []

        def fake_fetch(request: Request) -> str:
            seen.append(request.full_url)
            return page1 if len(seen) == 1 else page2

        result = read_board(board, fetch=fake_fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(seen, [board, "https://cualedro.sedelectronica.es/board/page2"])


class CualedroPlanningTests(unittest.TestCase):
    def test_plan_record_keeps_explicit_dates_and_attachments(self):
        records = parse_plan_rows(
            [{
                "id": "27484", "docnome": "PLAN XERAL DE ORDENACIÓN MUNICIPAL",
                "figura": "Plan Xeral de Ordenación Municipal", "fechaaddef": "2010-11-22",
                "fechabop": "2011-01-07", "fechadog": "2010-12-02",
            }],
            {"27484": {"datos_xerais": {"id": "27484"}, "elementos": [{
                "description": "Normativa", "componentes": [{
                    "pathesperado": "27484me001.pdf", "descripcion": "Documento normativo",
                }],
            }]}},
        )
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record["codigo_ine"], "32028")
        self.assertEqual(record["fecha_aprob"], "2010-11-22")
        self.assertEqual(record["fecha_publicacion"], "2010-12-02")
        self.assertEqual(record["fecha_bop"], "2011-01-07")
        self.assertEqual(
            record["documentos"][0]["url"],
            "https://siotuga.xunta.gal/siotuga/documentos/urbanismo/CUALEDRO/documents/27484me001.pdf",
        )


if __name__ == "__main__":
    unittest.main()
