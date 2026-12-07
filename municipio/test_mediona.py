import json
import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.mediona import BOARD_URL, _read_anuncios, parse_notice, parse_projects


class MedionaAdapterTests(unittest.TestCase):
    def test_planning_row_has_explicit_dates_and_no_invented_coordinates(self):
        page = """<table><tr><td>10-06-2012</td><td>12-01-2013</td><td></td>
        <td>Pla director urbanístic</td><td>2009/035861/B</td>
        <td>Comissió Territorial Urbanisme Barcelona</td><td>POUM</td>
        <td>DOGC núm. 6296, de 14 de gener de 2013</td><td></td><td></td>
        <td>Acta d'aprovació definitiva</td></tr></table>"""
        project = parse_projects(page)[0]
        self.assertEqual("2012-06-10", project["fecha_aprob"])
        self.assertEqual("2013-01-12", project["fecha_publicacion"])
        self.assertEqual("2009/035861/B", project["expediente"])
        self.assertIsNone(project["lat"])
        self.assertFalse(project["publication_ready"])

    def test_non_urbanism_notice_preserves_original_metadata_and_date(self):
        record = parse_notice({
            "id_edicte": "812280001_526",
            "titol": "Contractació operari de brigada",
            "descripcio": "Convocatòria pública de personal",
            "data_publicacio": "2026-12-03",
            "data_retirada": "2027-01-03",
            "tags": ["ACTIU"],
            "classificacions": [
                {"concepte": "Matèries", "categoria": "Recursos Humans", "subcategoria": "Dotació de personal", "tipus": 2},
                {"concepte": "Procedència", "categoria": "Interna", "subcategoria": "Àrea de Presidència", "tipus": 3},
            ],
        }, {"documents": [{"uuidEdicte": "doc-uuid"}], "adjunts": []})
        self.assertIn("operari", record["titulo"].lower())
        self.assertEqual("2026-12-03", record["fecha_publicacion"])
        self.assertEqual("2027-01-03", record["fecha_fin"])
        self.assertIn("Recursos Humans", record["categoria"])
        self.assertIn("Àrea de Presidència", record["procedimiento"])
        self.assertTrue(record["documentos"][0]["url"].startswith("https://"))

    def test_reads_all_listing_pages_and_unions_archive(self):
        lists = {
            "1": [
                [{"id_edicte": "812280001_1", "titol": "Oferta auxiliar", "data_publicacio": "01/12/2026", "classificacions": []}],
                [{"id_edicte": "812280001_2", "titol": "Aprovació planejament", "data_publicacio": "30/11/2026", "classificacions": []}],
            ],
            "2": [[{"id_edicte": "812280001_3", "titol": "Ordenança municipal", "data_publicacio": "01/01/2025", "classificacions": []}]],
        }
        calls = []

        def fake_json(request):
            url = urlparse(request.full_url)
            if url.path == "/api/edictes" and url.query:
                query = parse_qs(url.query)
                filters = json.loads(request.data.decode("utf-8"))
                state = filters["state"]
                page = int(query["page"][0])
                calls.append((state, page))
                rows = lists[state][page]
                return {"totalEdictes": sum(map(len, lists[state])), "totalPages": len(lists[state]), "edictes": rows}
            if "/api/edictes/" in url.path:
                return {"documents": [], "adjunts": []}
            raise AssertionError(request.full_url)

        result = _read_anuncios(BOARD_URL, fake_json)
        self.assertEqual(3, len(result.anuncios))
        self.assertEqual(3, result.clicks)
        self.assertFalse(result.truncated)
        self.assertEqual([("1", 0), ("1", 1), ("2", 0)], calls)
        self.assertEqual({"oferta auxiliar", "aprovació planejament", "ordenança municipal"},
                         {row["titulo"].lower() for row in result.anuncios})


if __name__ == "__main__":
    unittest.main()
