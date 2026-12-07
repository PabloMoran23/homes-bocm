import unittest

from municipio.adapters.sant_llorenc_savall import BOARD_URL, parse_notice, read_board_pages


def listing(title, notice_id, date, category, subcategory):
    return {
        "id_edicte": notice_id,
        "titol": title,
        "descripcio": "Descripció font: " + title,
        "data_publicacio": date,
        "data_retirada": "2027-01-18",
        "tags": ["ACTIU"],
        "classificacions": [
            {"concepte": "Matèries", "categoria": category, "subcategoria": subcategory},
            {"concepte": "Procedència", "categoria": "Interna - Àrea de gestió", "subcategoria": "Règim interior"},
            {"concepte": "Tipus de documents", "categoria": "Convocatòria", "subcategoria": "Convocatòria"},
        ],
    }


class SantLlorencSavallNoticeTests(unittest.TestCase):
    def test_notice_keeps_non_urbanism_category_and_document_metadata(self):
        row = listing("Convocatòria de plaça d'administratiu", "662240", "2026-12-02", "Recursos Humans", "Convocatòries de personal")
        parsed = parse_notice(row, {
            "id_edicte": "662240",
            "documents": [{"uuidEdicte": "c0a68fbd-4388-422f-b166-3f45e1eea7b1"}],
            "adjunts": [], "referencies": [], "tags": ["ACTIU"],
        }, '<Evidencia><Parametre nom="EXPEDIENT">2026/1450</Parametre><Parametre nom="FITXER">4020933.pdf</Parametre></Evidencia>')
        self.assertEqual(parsed["id"], "etauler-sant-llorenc-savall-662240")
        self.assertEqual(parsed["fecha_publicacion"], "2026-12-02")
        self.assertEqual(parsed["fecha_fin"], "2027-01-18")
        self.assertEqual(parsed["categoria"], "Recursos Humans")
        self.assertEqual(parsed["subcategoria"], "Convocatòries de personal")
        self.assertEqual(parsed["expediente"], "2026/1450")
        self.assertEqual(parsed["archivo"], "4020933.pdf")
        self.assertIn("c0a68fbd-4388-422f-b166-3f45e1eea7b1", parsed["enlaces_adjuntos"][0]["url"])

    def test_reads_all_reported_pages_and_preserves_every_subject(self):
        pages = {
            0: {"totalEdictes": 2, "totalPages": 2, "edictes": [
                listing("Borsa de treball", "101", "2026-12-02", "Recursos Humans", "Convocatòries de personal")]},
            1: {"totalEdictes": 2, "totalPages": 2, "edictes": [
                listing("Aprovació inicial del POUM", "102", "2026-11-30", "Urbanisme", "Planejament urbanístic")]},
        }
        calls = []

        def fake_get(url):
            calls.append(url)
            if "/edictes?" in url:
                import urllib.parse
                page = int(urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)["page"][0])
                return pages[page]
            notice_id = url.split("/edictes/")[1].split("?")[0]
            return {"id_edicte": notice_id, "documents": [], "adjunts": [], "referencies": []}

        result = read_board_pages(BOARD_URL, get_json=fake_get, page_size=1, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual([row["documento_id"] for row in result.anuncios], ["101", "102"])
        self.assertEqual([row["categoria"] for row in result.anuncios], ["Recursos Humans", "Urbanisme"])
        self.assertEqual(sum("/edictes?" in url for url in calls), 2)
        self.assertEqual(result.clicks, 4)

    def test_missing_page_is_partial(self):
        def fail(_url):
            raise OSError("temporary source error")

        result = read_board_pages(BOARD_URL, get_json=fail, delay_s=0)
        self.assertTrue(result.truncated)
        self.assertEqual(result.anuncios, [])


if __name__ == "__main__":
    unittest.main()
