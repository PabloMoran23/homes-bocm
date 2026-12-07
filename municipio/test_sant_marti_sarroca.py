"""Deterministic tests for the Sant Martí Sarroca e-Tauler reader."""
from __future__ import annotations

import unittest
from urllib.parse import parse_qs, urlparse
from unittest.mock import patch

from municipio.adapters import sant_marti_sarroca as adapter_module
from municipio.adapters.sant_marti_sarroca import (
    BOARD_URL,
    SantMartiSarrocaAdapter,
    _evidence_fields,
    parse_list_page,
)


def _item(eid: int, title: str, published: str) -> dict:
    return {
        "id_edicte": str(eid),
        "titol": title,
        "descripcio": "Anunci municipal",
        "data_publicacio": published,
        "data_retirada": "30/12/2026",
        "tags": ["ACTIU"],
        "classificacions": [],
    }


class SantMartiSarrocaReaderTests(unittest.TestCase):
    def test_parse_includes_non_urbanism_notice_and_explicit_dates(self):
        row = parse_list_page({"edictes": [_item(71, "Aprovació de la llista d'admesos al casal d'estiu", "03/06/2026")]})[0]
        self.assertTrue(row["titulo"].startswith("Aprovació de la llista"))
        self.assertEqual(row["fecha_publicacion"], "2026-06-03")
        self.assertEqual(row["fecha_fin"], "2026-12-30")
        self.assertEqual(row["id"], "etauler-822700000-71")

    def test_archive_list_parser_exposes_page_numbers_and_cards(self):
        page = '''<ul class="paginacio"><li><a href="?pag=2" aria-label="Pàgina 2">2</a></li><li class="article-item"><a href="/avis/123.html"><p class="subtitle">Ban municipal</p></a><div class="date">04/12/2026</div><div class="entradeta">Restriccions de trànsit</div></li></ul>'''
        rows, pages = adapter_module._parse_archive(page)
        self.assertEqual(pages, {2})
        self.assertEqual(rows[0]["titulo"], "Ban municipal")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(rows[0]["descripcion"], "Restriccions de trànsit")

    def test_reader_visits_each_page_and_returns_union_without_filtering(self):
        all_items = [_item(i, f"Comunicació municipal {i}", "04/12/2026") for i in range(1, 27)]
        list_pages = {0: all_items[:25], 1: all_items[25:]}
        requested_pages = []

        def fake_json(url: str, *, data=None):
            if "/edictes?" in url:
                page = int(parse_qs(urlparse(url).query)["page"][0])
                requested_pages.append(page)
                return {"totalEdictes": 26, "totalPages": 2, "edictes": list_pages[page]}
            if "/edictes/" in url:
                eid = url.split("/edictes/", 1)[1].split("?", 1)[0]
                return {
                    "id_edicte": eid,
                    "titol": f"Comunicació municipal {eid}",
                    "descripcio": "Anunci general, no necessàriament urbanístic",
                    "classificacions": [],
                    "documents": [],
                    "adjunts": [],
                }
            raise AssertionError(url)

        with patch.object(adapter_module, "_api_json", side_effect=fake_json), patch.object(
            adapter_module, "_get", return_value=b"<evidencia />"
        ), patch.object(adapter_module, "_archive_records", return_value=([], 0, 0, False)):
            result = SantMartiSarrocaAdapter("sant-marti-sarroca").read_anuncios(BOARD_URL)

        self.assertEqual(requested_pages, [0, 1])
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 26)
        self.assertEqual(result.anuncios[-1]["titulo"], "Comunicació municipal 26")
        self.assertIn("/evidencia?ens=822700000", result.anuncios[-1]["evidencia_url"])


    def test_signed_evidence_fields_are_preserved(self):
        xml = b'<Evidencia xmlns="urn:test"><Parametre nom="EXPEDIENT">2026_42</Parametre><Parametre nom="FITXER">bases.pdf</Parametre></Evidencia>'
        self.assertEqual(_evidence_fields(xml), {"expediente": "2026_42", "file": "bases.pdf"})


if __name__ == "__main__":
    unittest.main()
