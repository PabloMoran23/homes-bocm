import unittest

from municipio.adapters.cabrera_d_anoia import (
    CabreraDAnoiaAyuntamientoAdapter,
    parse_notice,
)


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class FakeSession:
    def __init__(self):
        self.calls = []

    def get(self, url, params=None, timeout=None):
        self.calls.append((url, params or {}))
        if "/inici" in url:
            return FakeResponse({})
        if url.endswith("/api/edictes"):
            page = int((params or {}).get("page", 0))
            records = {
                0: [{
                    "id_edicte": "1001",
                    "titol": "Convocatòria de plaça d'administratiu",
                    "descripcio": "Procés selectiu municipal.",
                    "data_publicacio": "2026-03-04",
                    "data_retirada": "2026-03-20",
                    "tags": ["ACTIU"],
                }],
                1: [{
                    "id_edicte": "1002",
                    "titol": "Aprovació inicial del pressupost",
                    "data_publicacio": "2026-02-01",
                    "data_retirada": "2026-02-18",
                    "tags": ["HISTORIC"],
                }],
            }[page]
            return FakeResponse({"totalEdictes": 2, "edictes": records})
        if "/api/edictes/" in url:
            notice_id = url.rsplit("/", 1)[-1]
            classifications = [
                {"concepte": "Matèries", "categoria": "Recursos Humans", "subcategoria": "Convocatòries"},
                {"concepte": "Procedència", "categoria": "Interna", "subcategoria": "Personal"},
                {"concepte": "Tipus de documents", "categoria": "Publicació", "subcategoria": "Anunci"},
            ]
            return FakeResponse({
                "id_edicte": notice_id,
                "titol": "Convocatòria de plaça d'administratiu" if notice_id == "1001" else "Aprovació inicial del pressupost",
                "descripcio": "Procés selectiu municipal.",
                "classificacions": classifications,
                "documents": [],
                "adjunts": [],
            })
        raise AssertionError(f"Unexpected URL: {url}")


class CabreraDAnoiaTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata(self):
        notice = parse_notice(
            {
                "id_edicte": "1001",
                "titol": "Convocatòria de plaça d'administratiu",
                "data_publicacio": "2026-03-04",
                "data_retirada": "2026-03-20",
            },
            {
                "classificacions": [
                    {"concepte": "Matèries", "categoria": "Recursos Humans", "subcategoria": "Convocatòries"},
                    {"concepte": "Procedència", "categoria": "Interna", "subcategoria": "Personal"},
                ],
                "documents": [],
            },
            "802880001",
        )
        self.assertEqual(notice["titulo"], "Convocatòria de plaça d'administratiu")
        self.assertEqual(notice["fecha_publicacion"], "2026-03-04")
        self.assertEqual(notice["fecha_fin"], "2026-03-20")
        self.assertEqual(notice["categoria"], "Recursos Humans / Convocatòries")
        self.assertEqual(notice["procedencia_fuente"], "Interna / Personal")
        self.assertIsNone(notice["tipo_documento_fuente"])
        self.assertIsNone(notice["procedimiento"])
        self.assertTrue(notice["url"].startswith("https://"))

    def test_reader_visits_all_pages_and_unions_notices(self):
        session = FakeSession()
        adapter = CabreraDAnoiaAyuntamientoAdapter(
            slug="cabrera-d-anoia", config={"board_id": "802880001"}
        )
        adapter._session = lambda: session
        result = adapter.read_anuncios("https://tauler.seu-e.cat/inici?idEns=802880001")
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"1001", "1002"})
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(
            sum(1 for url, _ in session.calls if url.endswith("/api/edictes")), 2
        )
        self.assertEqual(result.anuncios[0]["fuente"], "aoc_etauler")


if __name__ == "__main__":
    unittest.main()
