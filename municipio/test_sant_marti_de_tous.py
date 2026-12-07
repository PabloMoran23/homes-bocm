import unittest

from municipio.adapters.sant_marti_de_tous import (
    BOARD_URL,
    ENS_ID,
    SantMartiDeTousAyuntamientoAdapter,
    parse_page,
    parse_project_record,
)


def notice(notice_id, title, pub_date="2026-12-01"):
    return {
        "id_edicte": str(notice_id),
        "titol": title,
        "descripcio": "Anunci municipal",
        "data_publicacio": pub_date,
        "data_retirada": "2026-12-15",
        "tags": ["ACTIU"],
        "classificacions": [{
            "concepte": "Matèries",
            "categoria": "Ensenyament",
            "subcategoria": "",
            "tipus": 1,
        }],
    }


class FakeResponse:
    def __init__(self, payload=None, content=b""):
        self.payload = payload
        self.content = content

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class FakeSession:
    def __init__(self):
        self.headers = {}
        self.post_pages = []

    def post(self, url, json, timeout):
        self.post_pages.append((json["state"], int(url.split("page=")[1].split("&")[0])))
        state = json["state"]
        page = self.post_pages[-1][1]
        if state == "1":
            rows, pages = ([notice(10, "Aprovació d'ordenança")], 1)
        elif page == 0:
            rows, pages = ([notice(20, "Convocatòria de lloc de treball")], 2)
        else:
            rows, pages = ([notice(21, "Edicte de subvenció")], 2)
        return FakeResponse({"edictes": rows, "totalEdictes": len(rows), "totalPages": pages})

    def get(self, url, timeout):
        if "/evidencia?" in url:
            return FakeResponse(content=b'<Evidencia><Parametre nom="EXPEDIENT">2026/1</Parametre></Evidencia>')
        return FakeResponse({
            "referencies": [], "documents": [], "adjunts": [],
            "esmena": {}, "esmenat": {},
        })


class SantMartiDeTousParserTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_original_category(self):
        rows = parse_page({"edictes": [notice(90, "Convocatòria de lloc de treball")]})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], f"aoc-etauler-{ENS_ID}-90")
        self.assertEqual(rows[0]["titulo"], "Convocatòria de lloc de treball")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-01")
        self.assertEqual(rows[0]["categoria"][0]["categoria"], "Ensenyament")

    def test_reader_visits_all_active_and_archive_pages(self):
        adapter = SantMartiDeTousAyuntamientoAdapter("sant-marti-de-tous")
        fake = FakeSession()
        adapter.session_factory = lambda: fake
        result = adapter.read_anuncios(BOARD_URL)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 3)
        self.assertEqual(fake.post_pages, [("1", 0), ("2", 0), ("2", 1)])
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"10", "20", "21"})
        self.assertEqual(result.anuncios[1]["expediente"], "2026/1")

    def test_rpuc_project_preserves_published_metadata_and_document_link(self):
        row = parse_project_record(
            {"codi": "254639", "tema": "POUM", "instrumentca": "Pla general"},
            {
                "codintExp": 254639,
                "tema": "Pla d'ordenació urbanística municipal",
                "tipologiaCA": "Pla d'ordenació urbanística municipal",
                "numComplet": "2010 / 042871 / N",
                "dataAprovacio": "2012-09-21",
                "dataPublicacio": "2013-02-12",
                "documents": [{"idDocument": 17, "nomDocument": "Normes.pdf"}],
            },
        )
        self.assertEqual(row["id"], "rpuc-08226-254639")
        self.assertEqual(row["fecha_aprob"], "2012-09-21")
        self.assertEqual(row["fecha_publicacion"], "2013-02-12")
        self.assertIn("documentId=17", row["documentos"][0]["url"])
        self.assertIsNone(row["geometry"])


if __name__ == "__main__":
    unittest.main()
