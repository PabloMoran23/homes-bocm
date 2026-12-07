from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlparse

from municipio.adapters.santa_eulalia_de_riuprimer import SantaEulaliaDeRiuprimerAdapter


class SantaEulaliaAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = SantaEulaliaDeRiuprimerAdapter("santa-eulalia-de-riuprimer")

    def test_reads_all_pages_and_non_urbanism_notice(self):
        pages = {
            0: {
                "totalEdictes": 2, "totalPages": 2, "currentPage": 0,
                "edictes": [{
                    "id_edicte": "9001", "titol": "Convocatòria de plaça d'administratiu",
                    "descripcio": "Procés selectiu municipal", "data_publicacio": "2026-02-03",
                    "data_retirada": "2026-02-20", "tags": ["HISTORIC"],
                    "classificacions": [{"concepte": "Matèries", "categoria": "Recursos Humans", "subcategoria": "Dotació de personal"}],
                }],
            },
            1: {
                "totalEdictes": 2, "totalPages": 2, "currentPage": 1,
                "edictes": [{
                    "id_edicte": "9002", "titol": "Aprovació del padró fiscal municipal",
                    "descripcio": "Exposició pública del padró", "data_publicacio": "2026-03-01",
                    "data_retirada": "2026-03-18", "tags": ["HISTORIC"],
                    "classificacions": [{"concepte": "Tipus de documents", "categoria": "Publicació", "subcategoria": "Anunci"}],
                }],
            },
        }
        calls = []

        def fake_fetch(url, *, data=None, user_agent=None):
            calls.append(url)
            if "/api/edictes?page=" in url:
                page = int(url.split("page=", 1)[1].split("&", 1)[0])
                return pages[page]
            notice_id = url.split("/api/edictes/", 1)[1].split("?", 1)[0]
            item = next(row for page_data in pages.values() for row in page_data["edictes"] if row["id_edicte"] == notice_id)
            return {**item, "documents": [{"uuidEdicte": f"doc-{notice_id}", "uuidDiligencia": None}], "adjunts": [], "referencies": []}

        with tempfile.TemporaryDirectory() as tmp:
            result = self.adapter.read_anuncios(
                "https://tauler.seu-e.cat/inici?idEns=824760009",
                fetch_json=fake_fetch,
                evidence_dir=tmp,
            )
            self.assertTrue((Path(tmp) / "etauler_pages.json").exists())
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        non_urbanism = next(row for row in result.anuncios if row["id_edicte"] == "9001")
        self.assertEqual(non_urbanism["titulo"], "Convocatòria de plaça d'administratiu")
        self.assertEqual(non_urbanism["fecha_publicacion"], "2026-02-03")
        self.assertEqual(non_urbanism["categoria"], "Recursos Humans / Dotació de personal")
        self.assertTrue(non_urbanism["adjuntos"][0]["url"].startswith("https://"))
        self.assertEqual(len([c for c in calls if "/api/edictes?page=" in c]), 2)
        self.assertTrue(all(urlparse(row["url"]).scheme == "https" for row in result.anuncios))

    def test_page_failure_marks_partial(self):
        def fake_fetch(url, *, data=None, user_agent=None):
            if "page=0" in url:
                return {"totalEdictes": 2, "totalPages": 2, "currentPage": 0, "edictes": [{"id_edicte": "1", "titol": "Aviso", "tags": []}]}
            if "page=1" in url:
                raise OSError("simulated second-page outage")
            return {"id_edicte": "1", "titol": "Aviso", "documents": [], "adjunts": [], "referencies": []}

        result = self.adapter.read_anuncios(
            "https://tauler.seu-e.cat/inici?idEns=824760009", fetch_json=fake_fetch,
        )
        self.assertTrue(result.truncated)
        self.assertEqual(len(result.anuncios), 1)


if __name__ == "__main__":
    unittest.main()
