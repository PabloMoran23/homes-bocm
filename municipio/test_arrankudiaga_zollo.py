from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.arrankudiaga_zollo import (
    BASE_URL,
    BOARD_URL,
    ArrankudiagaZolloAyuntamientoAdapter,
)


def item(item_id: int, title: str, filename: str, created: str) -> dict:
    return {
        "Id": item_id,
        "GUID": f"00000000-0000-0000-0000-{item_id:012d}",
        "Title": title,
        "TituloEuskera": title + " EU",
        "Created": created,
        "Modified": created,
        "File": {
            "Name": filename,
            "UniqueId": f"10000000-0000-0000-0000-{item_id:012d}",
            "ServerRelativeUrl": f"/TablonDocumentos/{filename}",
        },
    }


class Response:
    def __init__(self, value: dict, url: str):
        self.value = value
        self.url = url

    def raise_for_status(self):
        return None

    def json(self):
        return self.value


class Session:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.visited = []

    def get(self, url, **kwargs):
        self.visited.append(url)
        payload = next(self.responses)
        return Response(payload, url)


class ArrankudiagaZolloAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = ArrankudiagaZolloAyuntamientoAdapter("arrankudiaga-zollo")

    def test_reads_all_pages_and_keeps_non_urbanism_notices(self):
        first_url = BASE_URL + "/_api/web/lists/getbytitle('TablonDocumentos')/items"
        second_url = BASE_URL + "/_api/web/lists/getbytitle('TablonDocumentos')/items?$skiptoken=Paged%3dTRUE%26p_ID%3d1"
        file_url = BASE_URL + "/_api/web/lists/getbytitle('TablonFicheros')/items"
        responses = [
            {"d": {"results": [item(1, "Aprobación inicial de una ordenanza fiscal", "ordenanza.pdf", "2026-11-10T10:00:00Z")], "__next": second_url}},
            {"d": {"results": [item(2, "Adjudicación de dos plazas de limpieza", "empleo.pdf", "2026-11-11T10:00:00Z")]}},
            {"d": {"results": [item(3, "Anexo", "anexo.pdf", "2026-11-12T10:00:00Z")] }},
        ]
        session = Session(responses)
        with patch("municipio.adapters.arrankudiaga_zollo.requests.Session", return_value=session):
            result = self.adapter.read_anuncios(BOARD_URL)

        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(len(session.visited), 3)
        titles = {row["titulo"] for row in result.anuncios}
        self.assertIn("Aprobación inicial de una ordenanza fiscal", titles)
        self.assertIn("Adjudicación de dos plazas de limpieza", titles)
        self.assertEqual(
            next(row for row in result.anuncios if row["titulo"].startswith("Aprobación"))["fecha_registro"],
            "2026-11-10",
        )

    def test_failed_page_marks_partial_capture(self):
        class FailingSession:
            def __init__(self):
                self.calls = 0

            def get(self, url, **kwargs):
                self.calls += 1
                if self.calls == 1:
                    return Response({"d": {"results": [item(1, "Aviso", "aviso.pdf", "2026-01-01T00:00:00Z")], "__next": url + "&skip=2"}}, url)
                raise OSError("temporary source failure")

        with patch("municipio.adapters.arrankudiaga_zollo.requests.Session", return_value=FailingSession()):
            result = self.adapter.read_anuncios(BOARD_URL)
        self.assertTrue(result.truncated)
        self.assertEqual(len(result.anuncios), 1)


if __name__ == "__main__":
    unittest.main()
