from __future__ import annotations

import json
import unittest
from urllib.parse import parse_qs, urlsplit

from municipio.adapters.olost import (
    BOARD_URL,
    MUNICIPAL_BOARD,
    OlostAyuntamientoAdapter,
)


def _notice(identifier: str, title: str, category: str) -> dict:
    return {
        "id_edicte": identifier,
        "titol": title,
        "descripcio": title + " Descripció original.",
        "data_publicacio": "2026-02-03",
        "data_retirada": "2026-02-23",
        "classificacions": [
            {"concepte": "Matèries", "categoria": category, "subcategoria": "Anunci", "tipus": 2}
        ],
        "tags": ["ACTIU"],
    }


class OlostAdapterTests(unittest.TestCase):
    def test_reads_all_pages_and_non_urbanism_category(self):
        pages = {
            0: {"totalEdictes": 2, "totalPages": 2, "edictes": [_notice("100", "Convocatòria de feina", "Recursos Humans")]},
            1: {"totalEdictes": 2, "totalPages": 2, "edictes": [_notice("101", "Aprovació d'un pla", "Urbanisme")]},
        }
        calls: list[str] = []

        def fake_fetch(url: str) -> bytes:
            calls.append(url)
            parsed = urlsplit(url)
            if parsed.path.endswith("/edictes"):
                page = int(parse_qs(parsed.query).get("page", ["0"])[0])
                return json.dumps(pages[page]).encode()
            if "/evidencia?" in url:
                return ("<Evidencia><Parametre nom='EXPEDIENT'>X2026000001</Parametre>"
                        "<Parametre nom='FITXER'>document.pdf</Parametre></Evidencia>").encode()
            if "/edictes/" in parsed.path:
                return json.dumps({"descripcio": "descripció ampliada", "referencies": [], "adjunts": [], "documents": []}).encode()
            if url == MUNICIPAL_BOARD:
                return b"<a href='https://www.olost.cat/gestio/arxius/aviso.pdf'>Anunci hist\xc3\xb2ric</a>"
            raise AssertionError(url)

        adapter = OlostAyuntamientoAdapter("olost")
        adapter._fetch = fake_fetch
        result = adapter.read_anuncios(BOARD_URL)

        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        notices = {row["documento_id"]: row for row in result.anuncios if row.get("documento_id")}
        self.assertEqual(set(notices), {"100", "101"})
        self.assertEqual(notices["100"]["categoria"][0], "Matèries/Recursos Humans/Anunci")
        self.assertEqual(notices["100"]["fecha_publicacion"], "2026-02-03")
        self.assertIn("/edictes/100/evidencia?ens=814960009", notices["100"]["url_evidencia"])
        self.assertEqual(notices["100"]["adjuntos"][0]["tipo"], "evidencia de publicación")
        self.assertTrue(any("page=1" in call for call in calls))
        legacy = next(row for row in result.anuncios if row["fuente"] == "web municipal")
        self.assertTrue(legacy["url"].startswith("https://"))
        self.assertNotIn(" ", legacy["url"])

    def test_marks_failed_page_as_truncated(self):
        def fake_fetch(url: str) -> bytes:
            parsed = urlsplit(url)
            if parsed.path.endswith("/edictes"):
                page = int(parse_qs(parsed.query).get("page", ["0"])[0])
                if page:
                    raise OSError("temporary page failure")
                return json.dumps({"totalEdictes": 2, "totalPages": 2, "edictes": [_notice("100", "Anunci", "General")] }).encode()
            if url == MUNICIPAL_BOARD:
                return b"<html></html>"
            raise AssertionError(url)

        adapter = OlostAyuntamientoAdapter("olost")
        adapter._fetch = fake_fetch
        result = adapter.read_anuncios(BOARD_URL)
        self.assertTrue(result.truncated)
        self.assertEqual(len(result.anuncios), 1)


if __name__ == "__main__":
    unittest.main()
