import unittest
from unittest.mock import patch

from municipio.adapters.corbera_d_ebre import parse_notice_page, read_notices
from municipio.gestiona_board import BoardResult


class CorberaDEbreNoticeTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_original_catalog_category(self):
        payload = {
            "totalEdictes": 1,
            "edictes": [{
                "id_edicte": "7721",
                "titol": "Convocatòria de plaça de personal",
                "descripcio": "Procés selectiu municipal",
                "data_publicacio": "08/03/2024",
                "data_retirada": None,
                "classificacions": [{"concepte": "Matèries", "categoria": "Recursos Humans"}],
                "tags": ["ACTIU"],
            }],
        }
        row = parse_notice_page(payload)[0]
        self.assertEqual(row["titulo"], "Convocatòria de plaça de personal")
        self.assertEqual(row["categoria"], "Recursos Humans")
        self.assertEqual(row["fecha_publicacion"], "2024-03-08")
        self.assertIsNone(row["fecha_fin"])
        self.assertEqual(row["id"], "etauler-4304830008-7721")

    def test_reads_all_pages_and_deduplicates_stable_ids(self):
        first = {
            "totalEdictes": 2,
            "edictes": [{"id_edicte": "1", "titol": "Aviso", "data_publicacio": "01/01/2024"}],
        }
        second = {
            "totalEdictes": 2,
            "edictes": [{"id_edicte": "1", "titol": "Aviso", "data_publicacio": "01/01/2024"},
                        {"id_edicte": "2", "titol": "Normativa", "data_publicacio": "02/01/2024"}],
        }

        class Response:
            def __init__(self, body, headers=None):
                self.body = body
                self.headers = headers or {}

            def raise_for_status(self):
                return None

            def json(self):
                return self.body

        calls = []

        def fake_get(url, *, params, **kwargs):
            if url.endswith("/categories"):
                return Response([])
            if url.endswith("/posts"):
                return Response([], {"X-WP-TotalPages": "1"})
            if "/edictes/" in url:
                return Response({"documents": [], "adjunts": []})
            calls.append((url, params["page"]))
            return Response(first if params["page"] == 0 else second)

        result = read_notices(
            "https://corbera.eadministracio.cat/board",
            get=fake_get,
            board_reader=lambda url: BoardResult(url, [], 0, False),
            page_size=1,
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([call[1] for call in calls if call[0].endswith("/edictes")], [0, 1])

    def test_reports_failed_page_as_truncated(self):
        class Response:
            headers = {}

            def raise_for_status(self):
                return None

            def json(self):
                return {"totalEdictes": 2, "edictes": [{"id_edicte": "1", "titol": "Aviso"}]}

        def fake_get(url, *, params, **kwargs):
            if url.endswith("/categories"):
                class CategoriesResponse:
                    headers = {}
                    def raise_for_status(self): return None
                    def json(self): return []
                return CategoriesResponse()
            if url.endswith("/posts"):
                class PostsResponse:
                    headers = {"X-WP-TotalPages": "1"}
                    def raise_for_status(self): return None
                    def json(self): return []
                return PostsResponse()
            if params.get("page") == 1:
                raise OSError("temporary denial")
            return Response()

        result = read_notices("https://corbera.eadministracio.cat/board", get=fake_get,
                              board_reader=lambda url: BoardResult(url, [], 0, False), page_size=1)
        self.assertEqual(len(result.anuncios), 1)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
