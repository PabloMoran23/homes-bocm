from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters import deltebre


def _api_row(identifier: str, title: str, category: str = "Diversos") -> dict:
    return {
        "id_edicte": identifier, "titol": title, "descripcio": f"Descripció de {title}",
        "data_publicacio": "2026-11-02", "data_retirada": "2026-11-20",
        "tags": ["ACTIU"],
        "classificacions": [{"concepte": "Matèries", "categoria": category,
                             "subcategoria": "Secretaria", "tipus": 2}],
    }


class DeltebreAdapterTests(unittest.TestCase):
    def test_api_parse_preserves_non_urbanism_notice_and_original_category(self):
        record = deltebre._parse_api_notice(_api_row("42", "Convocatòria de plaça d'auxiliar", "Oferta d'ocupació"))
        self.assertIn("Convocatòria de plaça", record["titulo"])
        self.assertEqual("Oferta d'ocupació", record["categoria"])
        self.assertIsNone(record["procedimiento"])
        self.assertEqual("2026-11-02", record["fecha_publicacion"])
        self.assertEqual("https://tauler.seu-e.cat/detall/42?idEns=4390180001", record["url"])

    def test_reads_all_pages_and_historical_state(self):
        first = {"currentPage": 0, "totalEdictes": 101,
                 "edictes": [_api_row(str(i), f"Avís de contractació {i}", "Contractació") for i in range(100)]}
        second = {"currentPage": 1, "totalEdictes": 101,
                  "edictes": [_api_row("100", "Aprovació d'un pla urbanístic", "Planejament urbanístic")]}

        def fake_json(url, *, method="GET", body=None):
            self.assertEqual("POST", method)
            self.assertEqual("0", body["state"])
            return first if "page=0" in url else second

        municipal_html = """<main class="entry-content"><h2>Tauler d'edictes</h2>
            <div class="elementor-widget-text-editor">Anunci consulta pública de l'ordenança</div>
            <p>Data inici: 17/10/2025 Data fi: 07/11/2025</p>
            <a href="https://deltebre.cat/anunci.pdf">Consulta l'edicte</a></main>"""
        response = type("Response", (), {"text": municipal_html, "url": deltebre.MUNICIPAL_BOARD_URL,
                                           "raise_for_status": lambda self: None})()
        with patch.object(deltebre, "_request_json", side_effect=fake_json), \
             patch.object(deltebre.requests, "get", return_value=response):
            result = deltebre.DeltebreAyuntamientoAdapter("deltebre").read_anuncios(deltebre.BOARD_URL)

        self.assertFalse(result.truncated)
        self.assertEqual(1, result.clicks)
        self.assertEqual(102, len(result.anuncios))
        self.assertEqual("Avís de contractació 0", result.anuncios[0]["titulo"])
        self.assertTrue(any(row["categoria"] == "Contractació" for row in result.anuncios))
        self.assertEqual("2025-10-17", result.anuncios[-1]["fecha_publicacion"])
        self.assertEqual("2025-11-07", result.anuncios[-1]["fecha_fin"])

    def test_planning_inventory_has_deterministic_project_ids(self):
        page = """<h2><a href="/wordpress/wp-content/uploads/2026/06/MPOUM-01.pdf">Modificació 001-22</a></h2>
                   <h2><a href="/wordpress/wp-content/uploads/2026/06/MPOUM-02.pdf">Modificació 002-22</a></h2>"""
        first = deltebre.parse_planning_inventory(page)
        second = deltebre.parse_planning_inventory(page)
        self.assertEqual(first, second)
        self.assertEqual(2, len(first))
        self.assertEqual("43901", first[0]["codigo_ine"])
        self.assertIsNone(first[0]["fecha"])

    def test_union_keeps_distinct_board_ids_with_same_title_and_date(self):
        first = deltebre._parse_api_notice(_api_row("100", "Edicte de bases"))
        second = deltebre._parse_api_notice(_api_row("101", "Edicte de bases"))
        merged = deltebre._merge_notice_records([first, second])
        self.assertEqual(2, len(merged))
        self.assertNotEqual(merged[0]["id"], merged[1]["id"])


if __name__ == "__main__":
    unittest.main()
