from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters import la_guijarrosa as adapter


def _row(source_id: str, title: str, category: str, when: str) -> dict:
    return {
        "type": "anuncios",
        "id": source_id,
        "attributes": {
            "titulo": title,
            "descripcion": title + " descripción oficial",
            "emitidoPor": "AYUNTAMIENTO DE LA GUIJARROSA",
            "categoria": category,
            "fecha": when,
        },
        "relationships": {
            "documentosAnuncio": {"data": [{"type": "documentos", "id": "doc-" + source_id}]}
        },
    }


def _payload(rows: list[dict], total: int) -> dict:
    included = [
        {"type": "documentos", "id": "doc-" + r["id"], "attributes": {"documento": r["id"] + ".pdf"}}
        for r in rows
    ]
    return {"data": rows, "included": included, "meta": {"totalCount": total}}


class LaGuijarrosaParserTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_category_date_and_attachment(self):
        payload = _payload(
            [_row("66000", "Exposición pública listas Censo Electoral", "BANDOS", "Tue Oct 13 14:50:34 CEST 2026")],
            1,
        )
        record = adapter.parse_page(
            payload,
            list_url=adapter._page_url("vigentes", 1, 8),
            list_kind="vigentes",
        )[0]
        self.assertEqual(record["categoria"], "BANDOS")
        self.assertEqual(record["fecha_publicacion"], "2026-10-13")
        self.assertEqual(record["url"], adapter.BOARD_URL + "/edicto/66000")
        self.assertEqual(
            record["adjuntos"],
            [{
                "documento_id": "doc-66000",
                "nombre": "66000.pdf",
                "url": adapter.OFVIRTUAL_ROOT + "/documento/doc-66000",
            }],
        )
        self.assertIsNone(record["fecha_fin"])

    def test_reads_all_pages_from_current_and_expired_lists_and_deduplicates(self):
        first_date = "Mon Dec 01 10:00:00 CET 2026"
        current_1 = _row("1", "Reglamento local", "NORMATIVA", first_date)
        current_2 = _row("2", "Aviso municipal", "BANDOS", first_date)
        expired_2 = _row("2", "Aviso municipal", "BANDOS", first_date)
        expired_3 = _row("3", "Arrendamiento", "PATRIMONIO", first_date)
        responses = {
            adapter._page_url("vigentes", 1, 2): _payload([current_1, current_2], 2),
            adapter._page_url("caducados", 1, 2): _payload([expired_2, expired_3], 3),
            adapter._page_url("caducados", 2, 2): _payload([_row("4", "Selección", "EMPLEO", first_date)], 3),
        }
        calls = []

        def fake_json(url, **kwargs):
            calls.append(url)
            return responses[url]

        with patch.object(adapter, "_public_token", return_value="public-test-token"), patch.object(
            adapter, "_json_request", side_effect=fake_json
        ):
            result = adapter.read_public_board(page_size=2)

        self.assertEqual(len(result.anuncios), 4)
        self.assertEqual(len(calls), 3)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"1", "2", "3", "4"})

    def test_failed_middle_page_keeps_rows_and_marks_capture_truncated(self):
        when = "Mon Dec 01 10:00:00 CET 2026"
        page1 = _payload([_row("1", "Bando", "BANDOS", when)], 2)
        empty_archive = _payload([], 0)
        calls = []

        def fake_json(url, **kwargs):
            calls.append(url)
            if url == adapter._page_url("vigentes", 1, 1):
                return page1
            if url == adapter._page_url("vigentes", 2, 1):
                raise adapter.LaGuijarrosaBoardError("temporary page failure")
            return empty_archive

        with patch.object(adapter, "_public_token", return_value="public-test-token"), patch.object(
            adapter, "_json_request", side_effect=fake_json
        ):
            result = adapter.read_public_board(page_size=1)

        self.assertEqual(len(result.anuncios), 1)
        self.assertTrue(result.truncated)
        self.assertEqual(len(calls), 3)


if __name__ == "__main__":
    unittest.main()
