from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.la_pobla_de_claramunt import (
    BOARD_URL,
    INE_EACAT,
    LaPoblaDeClaramuntAyuntamientoAdapter,
    _parse_evidence,
    parse_notice,
)


class LaPoblaDeClaramuntTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        item = {
            "id_edicte": "12345",
            "titol": "Conveni de col·laboració amb el Consell Comarcal",
            "descripcio": "Exposició pública durant quinze dies.",
            "data_publicacio": "2026-04-03",
            "data_retirada": "2026-04-24",
            "tags": ["HISTORIC"],
            "classificacions": [
                {"concepte": "Tipus de documents", "categoria": "Conveni", "subcategoria": None, "tipus": 1},
                {"concepte": "Procedència", "categoria": "Interna - Àrea de gestió", "subcategoria": "Presidència", "tipus": 3},
            ],
        }
        row = parse_notice(item)
        self.assertEqual(row["id"], "etauler-lapobladeclaramunt-12345")
        self.assertEqual(row["fecha_publicacion"], "2026-04-03")
        self.assertEqual(row["fecha_fin"], "2026-04-24")
        self.assertEqual(row["procedimiento"], "Conveni")
        self.assertEqual(row["clasificaciones"], item["classificacions"])
        self.assertIn("Conveni", row["titulo"])
        self.assertEqual(row["estado_fuente"], ["HISTORIC"])

    def test_reads_all_pages_and_deduplicates_ids(self):
        adapter = LaPoblaDeClaramuntAyuntamientoAdapter("la-pobla-de-claramunt")
        items = [
            {"id_edicte": str(n), "titol": f"Anunci {n}", "data_publicacio": "2026-01-02",
             "data_retirada": "2026-02-02", "tags": ["ACTIU"], "classificacions": []}
            for n in range(26)
        ]
        page_requests = []

        def fake_get(url):
            if url.endswith(f"/api/ens/{INE_EACAT}"):
                return {"codiEns": INE_EACAT}
            if "/api/edictes/" in url:
                notice_id = url.split("/api/edictes/", 1)[1].split("?", 1)[0]
                return {"id_edicte": notice_id, "titol": f"Anunci {notice_id}", "classificacions": [], "documents": []}
            raise AssertionError(url)

        def fake_post(url, payload):
            page = int(url.split("page=", 1)[1].split("&", 1)[0])
            page_requests.append((page, payload))
            start = page * 25
            # Last page deliberately repeats an ID to prove stable deduplication.
            data = items[start:start + 25]
            if page == 1:
                data = [items[24], *items[25:26]]
            return {"totalEdictes": 26, "edictes": data}

        adapter._get_json = fake_get
        adapter._post_json = fake_post
        with patch("municipio.adapters.la_pobla_de_claramunt.requests.get", side_effect=OSError("offline")) as evidence_get:
            result = adapter.read_anuncios(BOARD_URL)
        self.assertEqual([x[0] for x in page_requests], [0, 1])
        self.assertTrue(all(x[1] == {"state": "0"} for x in page_requests))
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 26)
        self.assertEqual(result.anuncios[-1]["documento_id"], "25")
        self.assertEqual(evidence_get.call_count, 26)

    def test_rejects_broken_page_as_truncated(self):
        adapter = LaPoblaDeClaramuntAyuntamientoAdapter("la-pobla-de-claramunt")
        adapter._get_json = lambda url: {"codiEns": INE_EACAT}
        adapter._post_json = lambda url, payload: {"totalEdictes": 1, "edictes": []}
        result = adapter.read_anuncios(BOARD_URL)
        self.assertTrue(result.truncated)
        self.assertEqual(result.anuncios, [])

    def test_signed_evidence_keeps_only_explicit_file_metadata(self):
        xml = """<Evidencia xmlns="urn:test"><EvidenciaSignada>
        <Parametre nom="EXPEDIENT">2026_1966</Parametre>
        <Parametre nom="FITXER">anunci Padel.pdf</Parametre>
        </EvidenciaSignada></Evidencia>"""
        self.assertEqual(_parse_evidence(xml), {"expediente": "2026_1966", "archivo": "anunci Padel.pdf"})
        self.assertEqual(_parse_evidence("not XML"), {})


if __name__ == "__main__":
    unittest.main()
