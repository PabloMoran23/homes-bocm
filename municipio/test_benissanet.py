import unittest

from municipio.adapters.benissanet import collect_notices, parse_notice, parse_planning_inventory


class BenissanetAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata_and_documents(self):
        summary = {
            "id_edicte": "900001",
            "titol": "CONVOCATÒRIA D'OCUPACIÓ TEMPORAL",
            "descripcio": "Borsa de treball municipal",
            "data_publicacio": "2026-02-03",
            "data_retirada": "2026-02-20",
            "tags": ["ACTIU"],
            "classificacions": [{"concepte": "Matèries", "categoria": "varis", "subcategoria": None, "tipus": 2}],
        }
        detail = {
            **summary,
            "documents": [{"uuidEdicte": "doc-uuid", "uuidDiligencia": "dil-uuid"}],
            "adjunts": [],
        }
        row = parse_notice(summary, detail)
        self.assertEqual(row["id"], "benissanet-etauler-900001")
        self.assertEqual(row["fecha_publicacion"], "2026-02-03")
        self.assertEqual(row["fecha_fin"], "2026-02-20")
        self.assertEqual(row["categoria"], "varis")
        self.assertEqual(len(row["adjuntos"]), 2)
        self.assertTrue(row["url"].startswith("https://"))

    def test_reads_all_pages_and_deduplicates(self):
        page1 = {
            "totalEdictes": 2, "totalPages": 2,
            "edictes": [
                {"id_edicte": "1", "titol": "Ordenança", "data_publicacio": "2026-01-02", "classificacions": []},
            ],
        }
        page2 = {
            "totalEdictes": 2, "totalPages": 2,
            "edictes": [
                {"id_edicte": "2", "titol": "Borsa de treball", "data_publicacio": "2026-01-03", "classificacions": []},
                {"id_edicte": "1", "titol": "Ordenança", "data_publicacio": "2026-01-02", "classificacions": []},
            ],
        }
        payloads = {
            "https://tauler.seu-e.cat/api/edictes?ens=4302650006&locale=ca&page=1": page1,
            "https://tauler.seu-e.cat/api/edictes?ens=4302650006&locale=ca&page=2": page2,
            "https://tauler.seu-e.cat/api/edictes/1?ens=4302650006&locale=ca": {},
            "https://tauler.seu-e.cat/api/edictes/2?ens=4302650006&locale=ca": {},
        }
        visited = []

        def fetch(url):
            visited.append(url)
            return payloads[url]

        result = collect_notices(fetch)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertIn("https://tauler.seu-e.cat/api/edictes?ens=4302650006&locale=ca&page=2", visited)

    def test_planning_inventory_requires_dated_official_rpuc_link(self):
        html = """
        <table><tr><th>Municipi</th><th>Instrument</th><th>Data publicació</th><th>Tema</th></tr>
        <tr><td>Benissanet</td><td>Modificació del POUM</td><td>16/11/2018</td>
        <td>Modificació puntual del carrer Nou 37</td>
        <td><a href="http://ptop.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=veure&amp;codintExp=282730&amp;fromPage=load">Veure</a></td></tr></table>
        """
        rows = parse_planning_inventory(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2018-11-16")
        self.assertEqual(rows[0]["url_documento"], "http://ptop.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=veure&codintExp=282730&fromPage=load")


if __name__ == "__main__":
    unittest.main()
