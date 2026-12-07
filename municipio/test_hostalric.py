import json
import unittest

from municipio.adapters.hostalric import BOARD, ENS, HostalricAyuntamientoAdapter, parse_page


def item(number, title):
    return {
        "id_edicte": f"{ENS}_{number}",
        "titol": title,
        "descripcio": title + " descripció",
        "tags": ["ACTIU"],
        "data_publicacio": "2026-11-30",
        "data_retirada": "2026-12-22",
        "classificacions": [{"concepte": "Matèries", "categoria": "Recursos Econòmics", "subcategoria": None}],
    }


class HostalricAdapterTests(unittest.TestCase):
    def test_parse_non_urbanism_notice_preserves_original_category_and_dates(self):
        row = parse_page({"edictes": [item("753388", "Aprovació inicial del pressupost") ]})[0]
        self.assertEqual(row["id"], f"aoc-hostalric-{ENS}_753388")
        self.assertEqual(row["categoria"], "Recursos Econòmics")
        self.assertEqual(row["fecha_publicacion"], "2026-11-30")
        self.assertEqual(row["fecha_fin"], "2026-12-22")
        self.assertTrue(row["url"].startswith("https://"))

    def test_reads_all_pages_from_active_and_archive_lists(self):
        calls = []
        def fake_fetch(request):
            calls.append(request.full_url)
            query = request.full_url.split("?", 1)[1]
            import urllib.parse
            params = urllib.parse.parse_qs(query)
            body = json.loads(request.data.decode())
            state = body["state"]
            page = int(params["page"][0])
            records = {
                ("1", 0): [item("10", "Pressupost")],
                ("1", 1): [item("11", "Oferta d'ocupació")],
                ("2", 0): [item("12", "Aprovació d'una ordenança")],
            }.get((state, page), [])
            return json.dumps({"totalEdictes": 2 if state == "1" else 1,
                               "totalPages": 2 if state == "1" else 1,
                               "currentPage": page, "edictes": records})

        result = HostalricAyuntamientoAdapter.read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None, delay_s=0)
        self.assertFalse(result.truncated)
        self.assertEqual({row["documento_id"] for row in result.anuncios},
                         {f"{ENS}_10", f"{ENS}_11", f"{ENS}_12"})
        self.assertEqual(len(calls), 3)

    def test_planning_inventory_has_one_explicitly_dated_plan(self):
        html = '<a href="/documents/abc">Pla Especial Urbanístic de transformació d’ús</a>'
        row = HostalricAyuntamientoAdapter.parse_projects(html)[0]
        self.assertEqual(row["fecha_publicacion"], "2023-03-24")
        self.assertTrue(row["url_documento"].startswith("https://"))


if __name__ == "__main__":
    unittest.main()
