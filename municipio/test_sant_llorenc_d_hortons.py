import unittest
from unittest.mock import patch

from municipio.adapters.sant_llorenc_d_hortons import (
    BOARD_URL,
    SantLlorencDHortonsAdapter,
    parse_notice,
)


class Response:
    def __init__(self, value=None):
        self.value = value

    def raise_for_status(self):
        return None

    def json(self):
        return self.value


class FakeSession:
    def __init__(self):
        self.headers = {}
        self.list_pages = []

    def get(self, url, timeout):
        if "inici" in url:
            return Response()
        return Response({"documents": [{"uuidEdicte": "document-uuid"}], "adjunts": []})

    def post(self, url, params, json, timeout):
        page = params["page"]
        self.list_pages.append(page)
        rows = [
            {"id_edicte": "71", "titol": "Borsa de treball d'auxiliar", "descripcio": "Convocatòria pública",
             "data_publicacio": "2026-04-03", "data_retirada": "2026-04-20", "tags": ["HISTORIC"],
             "classificacions": [{"concepte": "Matèries", "categoria": "Recursos Humans", "subcategoria": "Ocupació"}]},
            {"id_edicte": "72", "titol": "Aprovació inicial del POUM", "descripcio": "Planejament",
             "data_publicacio": "2026-04-04", "data_retirada": None, "tags": ["ACTIU"],
             "classificacions": [{"concepte": "Matèries", "categoria": "Urbanisme", "subcategoria": "Planejament"}]},
        ][page:page + 1]
        return Response({"edictes": rows, "totalPages": 2})


class SantLlorencAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        row = parse_notice({
            "id_edicte": 44, "titol": "Convocatòria borsa de treball", "descripcio": "Ocupació pública",
            "data_publicacio": "2026-01-02", "data_retirada": "2026-01-20",
            "classificacions": [{"concepte": "Matèries", "categoria": "Recursos Humans", "subcategoria": "Ocupació"}],
        })
        self.assertIn("borsa de treball", row["titulo"])
        self.assertEqual(row["categoria"], "Recursos Humans")
        self.assertEqual(row["fecha_publicacion"], "2026-01-02")
        self.assertEqual(row["fecha_fin"], "2026-01-20")
        self.assertTrue(row["url"].startswith("https://"))

    def test_reads_all_pages_and_retains_document_links(self):
        fake = FakeSession()
        with patch("municipio.adapters.sant_llorenc_d_hortons.requests.Session", return_value=fake), patch(
            "municipio.adapters.sant_llorenc_d_hortons.requests.get",
            return_value=Response({"documents": [{"uuidEdicte": "document-uuid"}], "adjunts": []}),
        ):
            result = SantLlorencDHortonsAdapter("sant-llorenc-d-hortons").read_anuncios(BOARD_URL)
        self.assertEqual(fake.list_pages, [0, 1])
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 2)
        self.assertEqual(result.anuncios[0]["adjuntos"][0]["uuid"], "document-uuid")


if __name__ == "__main__":
    unittest.main()
