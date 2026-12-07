from __future__ import annotations

import json
import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.cervia_de_ter import (
    BOARD_URL,
    CerviaDeTerAyuntamientoAdapter,
    _EdictesParser,
    _iso,
)


class CerviaDeTerAdapterTests(unittest.TestCase):
    def test_explicit_dates_are_normalized(self):
        self.assertEqual(_iso("23/07/2026"), "2026-07-23")
        self.assertEqual(_iso("2026-08-23T12:00:00"), "2026-08-23")
        self.assertIsNone(_iso(""))

    def test_municipal_bop_mirror_extracts_nonurbanism_notice(self):
        html = """<div class='hungryfeed_item'>
          <div class='hungryfeed_item_title'><a href='https://ssl4.ddgi.cat/bopV1/pdf/2026/136/202613606216.pdf'>Oferta pública d'ocupació</a></div>
          <div class='hungryfeed_item_description'>Exercici: 2026 Bop: 136-0 Edicte: 6216 AJUNTAMENT - Oferta pública d'ocupació</div>
        </div>"""
        parser = _EdictesParser()
        parser.feed(html)
        self.assertEqual(len(parser.records), 1)
        self.assertEqual(parser.records[0]["title"], "Oferta pública d'ocupació")
        self.assertEqual(parser.records[0]["number"], "6216")

    def test_reader_visits_all_pages_and_preserves_every_subject(self):
        items = [
            {"id_edicte": "100", "titol": "Aprovació d'una ordenança", "descripcio": "Reglament municipal",
             "data_publicacio": "2026-05-01", "data_retirada": "2026-06-01", "tags": ["HISTORIC"],
             "classificacions": [{"concepte": "Matèries", "categoria": "Normativa", "subcategoria": "Ordenances"}]},
            {"id_edicte": "101", "titol": "Oferta pública d'ocupació", "descripcio": "Una plaça",
             "data_publicacio": "02/05/2026", "data_retirada": "02/06/2026", "tags": ["HISTORIC"],
             "classificacions": [{"concepte": "Matèries", "categoria": "Personal", "subcategoria": "Selecció"}]},
        ]
        requested_pages: list[int] = []

        def fake_fetch(url: str) -> bytes:
            parsed = urlparse(url)
            if url == "https://cerviadeter.cat/seu-electronica/edictes/":
                return b"<html></html>"
            if parsed.path == "/api/edictes":
                query = parse_qs(parsed.query)
                page = int(query["page"][0])
                requested_pages.append(page)
                return json.dumps({"totalEdictes": 2, "totalPages": 2, "edictes": [items[page]]}).encode()
            if parsed.path.startswith("/api/edictes/") and parsed.path.endswith("/evidencia"):
                return b"<Evidencia><Parametre nom='EXPEDIENT'>X2026000123</Parametre><Parametre nom='FITXER'>aviso.pdf</Parametre></Evidencia>"
            eid = parsed.path.rsplit("/", 1)[-1]
            detail = {**items[int(eid) - 100], "documents": [], "referencies": [], "adjunts": []}
            return json.dumps(detail, ensure_ascii=False).encode()

        adapter = CerviaDeTerAyuntamientoAdapter("cervia-de-ter", {"fetch_bytes": fake_fetch})
        result = adapter.read_anuncios(BOARD_URL)
        self.assertEqual(requested_pages, [0, 1])
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        non_urbanism = next(x for x in result.anuncios if x["titulo"] == "Oferta pública d'ocupació")
        self.assertEqual(non_urbanism["categoria"], "Personal / Selecció")
        self.assertEqual(non_urbanism["origen_fuente"], "etauler")
        self.assertEqual(non_urbanism["fecha_publicacion"], "2026-05-02")
        self.assertEqual(non_urbanism["expediente"], "X2026000123")


if __name__ == "__main__":
    unittest.main()
