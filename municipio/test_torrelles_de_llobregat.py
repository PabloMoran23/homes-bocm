import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.torrelles_de_llobregat import (
    BOARD_URL,
    TorrellesDeLlobregatAyuntamientoAdapter,
    _mentioned_dates,
)


class _Response:
    def __init__(self, data):
        self.data = data

    def raise_for_status(self):
        return None

    def json(self):
        return self.data


class _Session:
    def __init__(self, pages, details):
        self.pages = pages
        self.details = details
        self.calls = []

    def get(self, url, params=None, timeout=None):
        params = params or {}
        self.calls.append((url, params))
        if url.endswith("/edictes"):
            return _Response(self.pages[params["page"]])
        edicte_id = url.rsplit("/", 1)[-1]
        return _Response(self.details.get(edicte_id, {}))


def _item(edicte_id, title, classification, date):
    return {
        "id_edicte": edicte_id,
        "titol": title,
        "descripcio": title,
        "data_publicacio": date,
        "data_retirada": None,
        "tags": ["ACTIU"],
        "classificacions": classification,
    }


class TorrellesAdapterTests(unittest.TestCase):
    def test_normalizes_explicit_article_dates(self):
        self.assertEqual(
            _mentioned_dates("En data 19 de febrer de 2026 i fins al 02.03.2026"),
            ["2026-02-19", "2026-03-02"],
        )

    def test_keeps_non_urbanism_notice_and_original_procedure(self):
        item = _item(
            "828960009_101",
            "Convocatòria de plaça d'administratiu",
            [
                {"concepte": "Matèries", "categoria": "Recursos Humans", "subcategoria": "Dotació de personal"},
                {"concepte": "Tipus de Document", "categoria": "Publicació", "subcategoria": "Anunci"},
            ],
            "2026-10-12",
        )
        row = TorrellesDeLlobregatAyuntamientoAdapter.parse_item(item)
        self.assertEqual(row["id"], "etauler-828960009_101")
        self.assertEqual(row["categoria"], "Recursos Humans / Dotació de personal")
        self.assertEqual(row["procedimiento"], "Publicació / Anunci")
        self.assertEqual(row["fecha_publicacion"], "2026-10-12")
        self.assertTrue(row["url"].startswith("https://"))

    def test_parses_rpuc_project_dates_and_document_metadata(self):
        item = {
            "codi": "292046",
            "codintExp": None,
            "municipi": "Torrelles de Llobregat",
            "tema": "Modificació puntual del Pla general",
            "data": "2025-08-13 00:00:00.0",
            "documents": None,
        }
        detail = {
            "codintExp": 292046,
            "municipi": "Torrelles de Llobregat",
            "tema": item["tema"],
            "dataAprovacio": "2025-07-17",
            "dataPublicacio": "2025-08-13",
            "numComplet": "2021 / 075380 / M",
            "documents": [{"idDocument": 653154, "nomDocument": "Projecte d'urbanització.pdf"}],
        }
        row = TorrellesDeLlobregatAyuntamientoAdapter.parse_project(item, detail)
        self.assertEqual(row["id"], "rpuc-torrelles-292046")
        self.assertEqual(row["fecha_aprob"], "2025-07-17")
        self.assertEqual(row["fecha_publicacion"], "2025-08-13")
        self.assertEqual(row["documentos"][0]["id_documento"], 653154)
        self.assertIsNone(row["geometry"])

    def test_reads_all_listing_pages_and_dedicated_archive_union(self):
        hr = [{"concepte": "Matèries", "categoria": "Recursos Humans", "subcategoria": "Dotació de personal"}]
        urbanism = [{"concepte": "Matèries", "categoria": "Urbanisme", "subcategoria": "Llicències urbanístiques"}]
        first = _item("828960009_1", "Convocatòria de personal", hr, "2026-10-01")
        second = _item("828960009_2", "Aprovació inicial del POUM", urbanism, "2026-09-30")
        session = _Session(
            {
                0: {"currentPage": 0, "totalPages": 2, "totalEdictes": 2, "edictes": [first]},
                1: {"currentPage": 1, "totalPages": 2, "totalEdictes": 2, "edictes": [second]},
            },
            {"828960009_1": {"documents": [{"uuidEdicte": "abc-1"}]}, "828960009_2": {}},
        )
        adapter = TorrellesDeLlobregatAyuntamientoAdapter("torrelles-de-llobregat")
        adapter.session = session
        adapter._read_municipal_lists = lambda existing: ([], False)
        result = adapter.read_anuncios(BOARD_URL)
        self.assertFalse(result.truncated)
        self.assertEqual([x["id"] for x in result.anuncios], ["etauler-828960009_1", "etauler-828960009_2"])
        self.assertEqual(result.anuncios[0]["categoria"], "Recursos Humans / Dotació de personal")
        self.assertEqual(result.anuncios[0]["adjunts"][0]["url"], "https://tauler.seu-e.cat/api/documents/abc-1/info?ens=828960009")
        listing_calls = [call for call in session.calls if call[0].endswith("/edictes")]
        self.assertEqual([call[1]["page"] for call in listing_calls], [0, 1])


if __name__ == "__main__":
    unittest.main()
