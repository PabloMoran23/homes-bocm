import unittest
from unittest.mock import Mock, patch

from municipio.adapters.sant_feliu_de_pallerols import (
    BOP_BOARD,
    SantFeliuDePallerolsAdapter,
    _iso_date,
    parse_bop_page,
    parse_etauler_evidence,
    parse_etauler_page,
)


class SantFeliuDePallerolsParserTests(unittest.TestCase):
    def test_source_dates_are_normalized_without_inventing_missing_dates(self):
        self.assertEqual(_iso_date("04/12/2026"), "2026-12-04")
        self.assertEqual(_iso_date("2026-12-04"), "2026-12-04")
        self.assertIsNone(_iso_date(None))
        self.assertIsNone(_iso_date("not a date"))

    def test_etauler_evidence_keeps_file_and_expediente_when_present(self):
        evidence = '<Evidencia><Parametre nom="EXPEDIENT">X2026000123</Parametre><Parametre nom="FITXER">edicte.pdf</Parametre></Evidencia>'
        self.assertEqual(parse_etauler_evidence(evidence), {"expediente": "X2026000123", "archivo_fuente": "edicte.pdf"})

    def test_etauler_preserves_non_urban_notice_and_original_classification(self):
        page = {
            "totalPages": 1,
            "edictes": [{
                "id_edicte": "1716160009_42",
                "titol": "Anunci llistat provisional elecció Jurat Popular",
                "descripcio": "Llista provisional de candidats a jurat popular",
                "tags": ["ACTIU"],
                "data_publicacio": "2026-12-04",
                "data_retirada": "2026-12-29",
                "classificacions": [
                    {"concepte": "Tipus de Document", "categoria": "Notificació", "subcategoria": None},
                    {"concepte": "Procedència", "categoria": "Interna", "subcategoria": "Serveis"},
                    {"concepte": "Matèries", "categoria": "Població", "subcategoria": None},
                ],
            }],
        }
        [notice] = parse_etauler_page(page, "1")
        self.assertEqual(notice["id"], "sfp-etauler-1716160009_42")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-04")
        self.assertEqual(notice["fecha_fin"], "2026-12-29")
        self.assertEqual(notice["categoria"], "Població")
        self.assertEqual(notice["procedimiento"], "Interna / Serveis")
        self.assertEqual(notice["clasificaciones_originales"][0]["categoria"], "Notificació")

    def test_bop_parser_keeps_absolute_document_url_and_municipal_item(self):
        html = '''<html><body><div class="hungryfeed_item"><a href="https://ssl4.ddgi.cat/bopV1/pdf/2026/233/2026233010502.pdf">AJUNTAMENT DE SANT FELIU DE PALLEROLS - Aprovació inicial del pressupost general</a><p>Exercici: 2026 Bop: 233-0 Edicte: 10502</p></div></body></html>'''
        [notice] = parse_bop_page(html, BOP_BOARD)
        self.assertEqual(notice["url"], "https://ssl4.ddgi.cat/bopV1/pdf/2026/233/2026233010502.pdf")
        self.assertEqual(notice["referencia_bop"], "2026233010502")
        self.assertEqual(notice["exercici_bop"], "2026")
        self.assertEqual(notice["numero_bop"], "233-0")
        self.assertEqual(notice["numero_edicio"], "10502")
        self.assertEqual(notice["fecha_publicacion"] if "fecha_publicacion" in notice else None, None)

    def test_pagination_visits_every_page_and_keeps_non_urban_notice(self):
        pages = {
            ("1", 0): {"totalPages": 2, "edictes": [{"id_edicte": "a", "titol": "AJUNTAMENT DE SANT FELIU DE PALLEROLS - Anunci de padró", "tags": ["ACTIU"]}]},
            ("1", 1): {"totalPages": 2, "edictes": [{"id_edicte": "b", "titol": "Borsa de treball", "tags": ["ACTIU"]}]},
            ("2", 0): {"totalPages": 1, "edictes": [{"id_edicte": "c", "titol": "Aprovació POUM", "tags": ["HISTORIC"]}]},
        }
        calls = []

        def fake_json(url, *, data=None):
            if data is not None:
                state = data["state"]
                page = int(url.split("page=", 1)[1].split("&", 1)[0])
                calls.append((state, page))
                return pages[(state, page)]
            notice_id = url.split("/edictes/", 1)[1].split("?", 1)[0]
            return details[notice_id]

        details = {
            "a": {"id_edicte": "a", "titol": "AJUNTAMENT DE SANT FELIU DE PALLEROLS - Anunci de padró", "descripcio": "Avís", "classificacions": [], "documents": [], "adjunts": [{"uuid": "attachment-a", "descripcio": "Fitxer de referència"}]},
            "b": {"id_edicte": "b", "titol": "Borsa de treball", "descripcio": "Convocatòria", "classificacions": [], "documents": []},
            "c": {"id_edicte": "c", "titol": "Aprovació POUM", "descripcio": "Aprovació", "classificacions": [], "documents": []},
        }

        adapter = SantFeliuDePallerolsAdapter("sant-feliu-de-pallerols")
        with patch.object(SantFeliuDePallerolsAdapter, "_json", side_effect=fake_json), \
             patch("municipio.adapters.sant_feliu_de_pallerols.requests.get") as get:
            bop_html = '<a href="https://ssl4.ddgi.cat/bopV1/pdf/2026/1/202610010001.pdf">AJUNTAMENT DE SANT FELIU DE PALLEROLS - Anunci de padró</a>'
            def fake_http(url, **kwargs):
                response = Mock()
                response.raise_for_status.return_value = None
                response.text = '<Evidencia />' if "/evidencia?" in url else bop_html
                response.url = BOP_BOARD
                return response
            get.side_effect = fake_http
            result = adapter.read_anuncios("https://tauler.seu-e.cat/inici?idEns=1716160009")
        titles = {row["titulo"] for row in result.anuncios}
        self.assertEqual(titles, {"AJUNTAMENT DE SANT FELIU DE PALLEROLS - Anunci de padró", "Borsa de treball", "Aprovació POUM"})
        self.assertEqual(calls, [("1", 0), ("1", 1), ("2", 0)])
        notice = next(row for row in result.anuncios if row["documento_id"] == "a")
        self.assertEqual(notice["adjuntos"][0]["url"], "https://tauler.seu-e.cat/api/documents/attachment-a/info?ens=1716160009")
        self.assertEqual(result.clicks, 3)
        self.assertFalse(result.truncated)
        self.assertTrue(any("padró" in title for title in titles))


if __name__ == "__main__":
    unittest.main()
