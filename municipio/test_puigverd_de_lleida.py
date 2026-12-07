from __future__ import annotations

import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.puigverd_de_lleida import (
    ETAULER_API,
    parse_etauler_item,
    parse_rpuc_project,
    read_etauler,
)


class PuigverdDeLleidaNoticeTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notice(self):
        calls: list[str] = []
        pages = {
            0: {
                "totalEdictes": 2,
                "totalPages": 2,
                "currentPage": 0,
                "edictes": [{
                    "id_edicte": "900001",
                    "titol": "Convocatòria de plaça d'administratiu",
                    "descripcio": "Selecció de personal temporal.",
                    "data_publicacio": "2026-02-03",
                    "data_retirada": "2026-02-17",
                    "classificacions": [{
                        "concepte": "Matèries",
                        "categoria": "Recursos Humans",
                        "subcategoria": None,
                    }],
                    "tags": ["HISTORIC"],
                }],
            },
            1: {
                "totalEdictes": 2,
                "totalPages": 2,
                "currentPage": 1,
                "edictes": [{
                    "id_edicte": "900002",
                    "titol": "Aprovació inicial del pressupost municipal",
                    "descripcio": "Edicte d'informació pública.",
                    "data_publicacio": "2026-02-04",
                    "data_retirada": "2026-03-06",
                    "classificacions": [{
                        "concepte": "Matèries",
                        "categoria": "Recursos Econòmics",
                        "subcategoria": None,
                    }],
                    "tags": ["HISTORIC"],
                }],
            },
        }

        def fake_fetch(url: str) -> dict:
            calls.append(url)
            parsed = urlparse(url)
            if parsed.path.endswith("/edictes"):
                page = int(parse_qs(parsed.query)["page"][0])
                return pages[page]
            if "/edictes/" in parsed.path:
                edicte_id = parsed.path.rsplit("/", 1)[-1]
                row = pages[0]["edictes"][0] if edicte_id == "900001" else pages[1]["edictes"][0]
                return {
                    **row,
                    "documents": [{"uuidEdicte": f"doc-{edicte_id}", "uuidDiligencia": None}],
                    "adjunts": [],
                    "referencies": [],
                }
            self.fail(f"unexpected endpoint: {url}")

        result = read_etauler(fetch_json=fake_fetch)

        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        employment = result.anuncios[0]
        self.assertEqual(employment["id"], "puigverd-etau-900001")
        self.assertEqual(employment["fecha_publicacion"], "2026-02-03")
        self.assertEqual(employment["fecha_fin"], "2026-02-17")
        self.assertIn("Recursos Humans", employment["categoria"])
        self.assertEqual(employment["adjuntos"][0]["url"],
                         f"{ETAULER_API}/documents/doc-900001/info?ens=2518260009")
        self.assertEqual(result.anuncios[1]["id"], "puigverd-etau-900002")
        self.assertEqual(len([url for url in calls if urlparse(url).path.endswith("/edictes")]), 2)

    def test_normalizes_explicit_dates_and_preserves_source_classification(self):
        notice = parse_etauler_item(
            {
                "id_edicte": "42",
                "titol": "Anunci d'informació pública",
                "data_publicacio": "06/12/2026",
                "data_retirada": None,
                "classificacions": [{"concepte": "Tipus de documents", "categoria": "Publicació",
                                     "subcategoria": "Edicte"}],
            },
            {"descripcio": "Text original", "classificacions": [{"concepte": "Matèries",
                                                                    "categoria": "Contractació pública"}]},
        )
        self.assertEqual(notice["fecha_publicacion"], "2026-12-06")
        self.assertIsNone(notice["fecha_fin"])
        self.assertEqual(notice["descripcion"], "Text original")
        self.assertIn("Contractació pública", notice["categoria"])
        self.assertEqual(notice["url"], "https://tauler.seu-e.cat/detall?idEns=2518260009&idEdicte=42")

    def test_rpuc_plan_keeps_documented_dates_and_public_document_links(self):
        project = parse_rpuc_project(
            {
                "codi": "55382",
                "municipi": "Puigverd de Lleida",
                "tema": "Normes subsidiàries de planejament",
                "instrumentca": "Normes subsidiàries tipus a i tipus b",
                "vigencia": "SI",
                "nomComplet": "1991 / 000406 / L",
            },
            {
                "dataAprovacio": "1991-12-11",
                "dataPublicacio": "1992-02-03",
                "numComplet": "1991 / 000406 / L",
                "documents": [{"idDocument": 2552, "nomDocument": "Dun.pdf"}],
            },
        )
        self.assertEqual(project["id"], "puigverd-rpuc-25182-55382")
        self.assertEqual(project["fecha_acuerdo"], "1991-12-11")
        self.assertEqual(project["fecha_publicacion"], "1992-02-03")
        self.assertEqual(project["fase"], "vigente")
        self.assertIn("documentId=2552", project["documentos"][0]["url"])


if __name__ == "__main__":
    unittest.main()
