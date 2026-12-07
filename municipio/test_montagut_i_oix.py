from __future__ import annotations

import json
import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.montagut_i_oix import (
    BOARD_URL,
    MUNICIPAL_EDICTS,
    MontagutIOixAdapter,
)


def _item(identity: str, title: str, state: str = "HISTORIC") -> dict:
    return {
        "id_edicte": identity,
        "titol": title,
        "descripcio": "Description from source",
        "data_publicacio": "2025-03-04",
        "data_retirada": "2025-03-20" if state == "HISTORIC" else None,
        "tags": [state],
        "classificacions": [
            {"concepte": "Matèries", "categoria": "Recursos Humans", "subcategoria": "Selecció"},
            {"concepte": "Tipus de Document", "categoria": "Publicació", "subcategoria": "Anunci"},
        ],
    }


class MontagutIOixTests(unittest.TestCase):
    def test_all_notice_subjects_and_api_pagination_are_preserved(self) -> None:
        calls: list[tuple[str, str | None]] = []

        def fake_fetch(url: str, *, data=None, headers=None, timeout=30) -> bytes:
            if url == MUNICIPAL_EDICTS:
                return """<a href='https://ssl4.ddgi.cat/bopV1/pdf/2026/10/202610010001.pdf'>AJUNTAMENT DE MONTAGUT I OIX - Aprovació inicial pressupost</a>""".encode()
            if "/api/edictes/" in url:
                identity = url.split("/api/edictes/", 1)[1].split("?", 1)[0]
                return json.dumps({"id_edicte": identity, "documents": [{"uuidEdicte": f"doc-{identity}"}], "adjunts": []}).encode()
            params = parse_qs(urlparse(url).query)
            filters = json.loads(data.decode())
            state = filters["state"]
            page = int(params["page"][0])
            calls.append((state, str(page)))
            if state == "1":
                return json.dumps({"totalPages": 1, "edictes": [_item("1710960009_1", "Convocatòria de personal", "ACTIU")]}).encode()
            if page == 0:
                return json.dumps({"totalPages": 2, "edictes": [_item("1710960009_2", "Aprovació d'ordenança")]}).encode()
            return json.dumps({"totalPages": 2, "edictes": [_item("1710960009_3", "Aprovació inicial del POUM")]}).encode()

        adapter = MontagutIOixAdapter("montagut-i-oix", {"fetch_bytes": fake_fetch})
        result = adapter.read_anuncios(BOARD_URL)
        by_title = {row["titulo"]: row for row in result.anuncios}
        self.assertEqual(len(result.anuncios), 4)
        self.assertIn("Convocatòria de personal", by_title)
        self.assertIn("Aprovació d'ordenança", by_title)
        self.assertIn("Aprovació inicial del POUM", by_title)
        self.assertTrue(any("Aprovació inicial pressupost" in title for title in by_title))
        self.assertEqual(by_title["Aprovació d'ordenança"]["fecha_publicacion"], "2025-03-04")
        self.assertEqual(by_title["Aprovació d'ordenança"]["categoria"], "Recursos Humans / Selecció")
        self.assertEqual(by_title["Aprovació d'ordenança"]["procedimiento"], "Publicació / Anunci")
        self.assertIn("/api/documents/doc-1710960009_2/info?ens=1710960009", by_title["Aprovació d'ordenança"]["adjuntos"][0])
        self.assertEqual(calls, [("1", "0"), ("2", "0"), ("2", "1")])
        self.assertFalse(result.truncated)

    def test_page_failure_marks_partial_result(self) -> None:
        def failing_fetch(url: str, *, data=None, headers=None, timeout=30) -> bytes:
            if url == MUNICIPAL_EDICTS:
                return b"<html></html>"
            if "/api/edictes/" in url:
                identity = url.split("/api/edictes/", 1)[1].split("?", 1)[0]
                return json.dumps({"id_edicte": identity, "documents": [], "adjunts": []}).encode()
            filters = json.loads(data.decode())
            if filters["state"] == "1":
                return json.dumps({"totalPages": 1, "edictes": [_item("x", "Notice", "ACTIU")]}).encode()
            raise OSError("archive unavailable")

        result = MontagutIOixAdapter("montagut-i-oix", {"fetch_bytes": failing_fetch}).read_anuncios(BOARD_URL)
        self.assertEqual(len(result.anuncios), 1)
        self.assertTrue(result.truncated)

    def test_planning_parser_captures_official_instruments(self) -> None:
        source = """<h1>Urbanisme</h1><p>1. Modificació Puntual de les NNSS Ordenació dels habitatges a la zona RII. Art. 91.8.</p><p>2. Modificació puntual NNSS (02/2013) EDAR d’Oix.</p><p>3. Modificació puntual NNSS serveis tècnics.</p><p>4. Modificació puntual NNSS usos casc antic.</p>"""
        rows = MontagutIOixAdapter.parse_projects(source)
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(row["fecha_publicacion"] is None for row in rows))


if __name__ == "__main__":
    unittest.main()
