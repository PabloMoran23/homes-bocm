import unittest

from municipio.adapters.bordils import collect_notices, parse_evidence, parse_notice, parse_planning_page


class BordilsNoticeTests(unittest.TestCase):
    def test_notice_parser_preserves_non_urbanism_notice_and_original_metadata(self):
        item = {
            "id_edicte": "1702550006_12345",
            "titol": "Convocatòria de plaça d'administratiu",
            "descripcio": "Bases del procés selectiu",
            "data_publicacio": "2026-03-04",
            "data_retirada": "2026-03-20",
            "classificacions": [{"concepte": "Matèria", "categoria": "Recursos humans", "subcategoria": "Selecció"}],
            "tags": ["ACTIU"],
        }
        detail = {"documents": [{"uuidEdicte": "doc-123"}], "adjunts": [],
                  "classificacions": item["classificacions"]}
        row = parse_notice(item, detail)
        self.assertEqual(row["id"], "tauler-bordils-1702550006_12345")
        self.assertEqual(row["titulo"], "Convocatòria de plaça d'administratiu")
        self.assertEqual(row["fecha_publicacion"], "2026-03-04")
        self.assertEqual(row["fecha_fin"], "2026-03-20")
        self.assertEqual(row["fecha_retirada"], "2026-03-20")
        self.assertIn("Recursos humans", row["categoria"])
        self.assertEqual(row["estado_tablero"], "ACTIU")
        self.assertEqual(row["adjuntos"][0]["url"],
                         "https://tauler.seu-e.cat/api/documents/doc-123/info?ens=1702550006")

    def test_reads_all_pages_and_keeps_mixed_subjects_without_filtering(self):
        notices = [
            {"id_edicte": "1702550006_1", "titol": "Anunci d'urbanisme", "descripcio": "Planejament",
             "data_publicacio": "2026-01-02", "classificacions": [{"concepte": "Matèria", "categoria": "Urbanisme"}]},
            {"id_edicte": "1702550006_2", "titol": "Convocatòria de feina", "descripcio": "Selecció de personal",
             "data_publicacio": "2026-02-03", "classificacions": [{"concepte": "Matèria", "categoria": "Ocupació"}]},
        ]
        calls = []

        def fake_fetch(url, **kwargs):
            calls.append(url)
            if "/edictes/" in url:
                notice_id = url.split("/edictes/", 1)[1].split("?", 1)[0]
                return {"id_edicte": notice_id, "documents": [], "adjunts": []}
            page = int(url.split("page=", 1)[1].split("&", 1)[0])
            return {"totalPages": 2, "edictes": [notices[page]]}

        evidence = '<Evidencia><Parametre nom="EXPEDIENTE">X2026/4</Parametre><Parametre nom="FITXER">bases.pdf</Parametre></Evidencia>'
        result = collect_notices(fake_fetch, page_size=1, detail_workers=1,
                                 fetch_text=lambda url: evidence)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 2)
        self.assertEqual([row["documento_id"] for row in result.anuncios],
                         ["1702550006_1", "1702550006_2"])
        self.assertEqual(len(result.anuncios), 2)
        self.assertTrue(any("/edictes/1702550006_2?" in url for url in calls))
        self.assertIn("Ocupació", result.anuncios[1]["categoria"])
        self.assertEqual(result.anuncios[0]["expediente"], "X2026/4")
        self.assertEqual(result.anuncios[0]["archivo"], "bases.pdf")

    def test_signed_evidence_parser_keeps_official_file_and_case_number(self):
        xml = '<Evidencia xmlns="urn:test"><Parametre nom="ENS">1</Parametre><Parametre nom="EXPEDIENTE">X2026/7</Parametre><Parametre nom="FITXER">edict.pdf</Parametre></Evidencia>'
        self.assertEqual(parse_evidence(xml), {"EXPEDIENTE": "X2026/7", "FITXER": "edict.pdf"})


class BordilsPlanningTests(unittest.TestCase):
    def test_planning_inventory_has_stable_project_rows(self):
        html = """
        <h2>Planejament vigent</h2>
        <a href="/ca/medi-ambient-i-serveis-tecnics/gestio-de-l-entorn-natural/mapa-i-planols/">Mapa i plànols</a>
        <a href="https://docs.hoobaweb.com/2558/nnss.pdf">Normes subsidiàries de planejament (PDF)</a>
        <a href="/files/plano-general.pdf">Plànol general (PDF)</a>
        <p>Modificació puntual de les normes subsidiàries de Bordils 1/2022</p>
        """
        rows = parse_planning_page(html)
        self.assertGreaterEqual(len(rows), 3)
        self.assertEqual(len({row["id"] for row in rows}), len(rows))
        self.assertNotIn("Mapa i plànols", [row["titulo"] for row in rows])
        self.assertTrue(all(row["lat"] is None and row["lon"] is None for row in rows))


if __name__ == "__main__":
    unittest.main()
