import unittest

from municipio.adapters.ripollet import INE_MUN, MUNICIPIO, parse_rpuc_payload


class RipolletRPUCTests(unittest.TestCase):
    def test_keeps_only_ripollet_and_parses_dates(self) -> None:
        payload = {
            "infoFiltre": MUNICIPIO,
            "totals": 2,
            "llistat": [
                {
                    "codi": "300740",
                    "municipi": MUNICIPIO,
                    "tema": "Modificació puntual a l'espai Pere Quart",
                    "instrumentca": "Modificació de pla general d'ordenació",
                    "nomComplet": "2024 / 083120 / M",
                    "data": "2024-06-01 00:00:00.0",
                    "dataPublicacio": None,
                },
                {
                    "codi": "252472",
                    "municipi": "Barcelona",
                    "tema": "Pla territorial metropolità de Barcelona",
                    "instrumentca": "Pla territorial general",
                },
                {
                    "codi": "",
                    "municipi": MUNICIPIO,
                    "tema": "Sense codi",
                },
            ],
        }
        rows = parse_rpuc_payload(payload)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Modificació puntual a l'espai Pere Quart")
        self.assertEqual(rows[0]["fecha"], "2024-06-01")
        self.assertEqual(rows[0]["expte"], "2024 / 083120 / M")
        self.assertEqual(rows[0]["codigo_ine"], INE_MUN)
        self.assertEqual(rows[0]["origen"], "rpuc")
        self.assertIn("300740", rows[0]["url"])
        self.assertEqual(INE_MUN, "08180")


if __name__ == "__main__":
    unittest.main()
