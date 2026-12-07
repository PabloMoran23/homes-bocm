from __future__ import annotations

import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.batea import parse_planning, read_batea_anuncios


def _summary(edicte_id: str, title: str, category: str) -> dict:
    return {
        "id_edicte": edicte_id,
        "titol": title,
        "descripcio": "Descripción publicada",
        "data_publicacio": "2026-02-03",
        "data_retirada": None,
        "classificacions": [
            {"concepte": "Matèries", "categoria": category, "subcategoria": None, "tipus": 2},
            {"concepte": "Procedència", "categoria": "Secretaria", "subcategoria": "Altres", "tipus": 3},
        ],
        "tags": ["ACTIU"],
    }


class BateaAnunciosTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notice(self) -> None:
        first = _summary("7001", "Convocatòria de plaça d'auxiliar", "Personal")
        second = _summary("7002", "Aprovació inicial del pressupost", "Hisenda")
        pages = {
            0: {"totalEdictes": 2, "totalPages": 2, "currentPage": 0, "edictes": [first]},
            1: {"totalEdictes": 2, "totalPages": 2, "currentPage": 1, "edictes": [second]},
        }
        calls: list[str] = []

        def fake_json(url: str):
            calls.append(url)
            parsed = urlparse(url)
            if parsed.path.endswith("/edictes"):
                page = int(parse_qs(parsed.query)["page"][0])
                return pages[page]
            edicte_id = parsed.path.rsplit("/", 1)[-1]
            return {"id_edicte": edicte_id, "classificacions": pages[0 if edicte_id == "7001" else 1]["edictes"][0]["classificacions"]}

        result = read_batea_anuncios(
            "https://tauler.seu-e.cat/inici?idEns=4302280001", get_json=fake_json
        )

        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 2)
        self.assertEqual([row["documento_id"] for row in result.anuncios], ["7001", "7002"])
        employment = result.anuncios[0]
        self.assertEqual(employment["categoria"], "Personal")
        self.assertEqual(employment["procedimiento"], "Secretaria / Altres")
        self.assertEqual(employment["fecha_publicacion"], "2026-02-03")
        self.assertEqual(employment["id"], "etauler-batea-4302280001-7001")
        self.assertTrue(any("page=1" in url for url in calls))

    def test_planning_inventory_only_emits_batea_records(self) -> None:
        rows = parse_planning({"totals": 2, "llistat": [
            {"codi": "31171", "municipi": "Batea", "tema": "Normes subsidiàries", "vigencia": "SI", "data": "1999-05-25 00:00:00.0"},
            {"codi": "243313", "municipi": "Tortosa", "tema": "Pla territorial", "vigencia": "SI", "data": None},
        ]})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["codigo_ine"], "43022")
        self.assertEqual(rows[0]["fecha"], "1999-05-25")


if __name__ == "__main__":
    unittest.main()
