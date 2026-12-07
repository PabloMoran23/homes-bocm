import unittest
from urllib.parse import parse_qs, urlparse
from unittest.mock import patch

from municipio.adapters.tremp import TrempAyuntamientoAdapter, read_board, parse_notice


class TrempBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_preserves_non_urbanism_notice(self):
        calls = []

        def fake_json(url, *, data=None):
            parsed = urlparse(url)
            params = parse_qs(parsed.query)
            state = data["state"]
            page = int(params["page"][0])
            calls.append((state, page))
            if state == "1":
                notices = [{
                    "id_edicte": "2523470005_10001",
                    "titol": "Convocatòria de plaça de tècnic municipal",
                    "descripcio": "Exp. X2026001234. Procediment ordinari. Bases de selecció.",
                    "data_publicacio": "2026-03-02",
                    "data_retirada": "20/03/2026",
                    "tags": ["ACTIU"],
                    "classificacions": [{"concepte": "Matèries", "categoria": "Recursos Humans"}],
                }]
                return {"totalEdictes": 2, "edictes": notices if page == 0 else [{
                    "id_edicte": "2523470005_10002", "titol": "Aprovació d'un projecte urbanístic",
                    "descripcio": "", "data_publicacio": "2026-03-01", "data_retirada": None,
                    "tags": ["ACTIU"], "classificacions": [],
                }]}
            # Empty archive is a valid, complete list in this deterministic fixture.
            return {"totalEdictes": 0, "edictes": []}

        with patch("municipio.adapters.tremp.LIST_SIZE", 1):
            result = read_board("https://tauler.seu.cat/inici.do?idens=2523470005", get_json=fake_json)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 3)  # two active pages plus the empty archive page
        self.assertEqual(calls, [("1", 0), ("1", 1), ("2", 0)])
        self.assertEqual(len(result.anuncios), 2)
        notice = result.anuncios[0]
        self.assertEqual(notice["categoria"][0]["categoria"], "Recursos Humans")
        self.assertEqual(notice["expediente"], "X2026001234")
        self.assertEqual(notice["fecha_publicacion"], "2026-03-02")
        self.assertEqual(notice["fecha_fin"], "2026-03-20")
        self.assertEqual(notice["procedimiento"], "Procediment ordinari")
        self.assertTrue(notice["url"].startswith("https://"))

    def test_stable_ids_and_rejects_unexpected_host(self):
        item = {"id_edicte": "2523470005_55", "titol": "Edicte", "classificacions": []}
        a = parse_notice(item, state="1")
        b = parse_notice(item, state="2")
        self.assertEqual(a["id"], b["id"])
        with self.assertRaises(ValueError):
            read_board("https://example.org/board")

    def test_rpuc_current_planning_inventory(self):
        def fake_json(url, *, data=None):
            if "/basica?" in url:
                return {"totals": 1, "llistat": [{
                    "codi": "258442", "tema": "POUM de Tremp", "instrumentca": "POUM",
                }]}
            if "/detall?" in url:
                return {
                    "tema": "POUM de Tremp", "numComplet": "2011 / 045876 / L",
                    "dataAprovacio": "2012-08-01", "dataPublicacio": "2012-11-08",
                    "documents": [{"idDocument": 123, "nomDocument": "Normativa.pdf"}],
                }
            self.fail(f"Unexpected RPUC request: {url}")

        records = TrempAyuntamientoAdapter.read_proyectos(get_json=fake_json)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["fecha_aprob"], "2012-08-01")
        self.assertEqual(records[0]["expediente"], "2011 / 045876 / L")
        self.assertIn("Normativa.pdf", records[0]["adjuntos"][0]["nombre"])


if __name__ == "__main__":
    unittest.main()
