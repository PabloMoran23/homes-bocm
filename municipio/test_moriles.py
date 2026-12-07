import unittest
from unittest.mock import patch

import requests

from municipio.adapters.moriles import BOARD_URL, parse_page, read_moriles_board


def item(identifier, title, category, date):
    return {
        "type": "anuncios",
        "id": str(identifier),
        "attributes": {"titulo": title, "descripcion": "Descripción publicada", "emitidoPor": "AYUNTAMIENTO DE MORILES",
                       "categoria": category, "fecha": date},
        "relationships": {"documentosAnuncio": {"data": [{"type": "documentos", "id": str(identifier) + "7"}]}},
    }


def payload(records, total):
    included = [{"type": "documentos", "id": row["relationships"]["documentosAnuncio"]["data"][0]["id"],
                 "attributes": {"documento": "Anuncio oficial.pdf"}} for row in records]
    return {"data": records, "included": included, "meta": {"totalCount": total}}


class MorilesBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_published_fields(self):
        source = payload([item("9001", "Convocatoria de pleno", "PLENO", "Mon Dec 02 14:21:01 CET 2026")], 1)
        record = parse_page(source)[0]
        self.assertEqual(record["categoria"], "PLENO")
        self.assertEqual(record["fecha_publicacion"], "2026-12-02")
        self.assertEqual(record["url"], BOARD_URL + "/edicto/9001")
        self.assertEqual(record["adjuntos"][0]["nombre"], "Anuncio oficial.pdf")
        self.assertEqual(record["id"], "eprinsa-moriles-edict-9001")

    def test_reads_all_pages_of_current_and_archived_lists(self):
        current = payload([item("1", "Anuncio de padrón", "PADRONES COBRATORIOS", "Mon Dec 01 10:00:00 CET 2026")], 1)
        archived_page_1 = payload([item(str(i), f"Aviso {i}", "ANUNCIOS VARIAS MATERIAS", "Mon Oct 01 10:00:00 CET 2026") for i in range(2, 10)], 9)
        archived_page_2 = payload([item("10", "Convocatoria deportiva", "Deportes", "Mon Sep 01 10:00:00 CET 2026")], 9)

        def fake_list(_session, _token_value, page, vigente):
            if vigente:
                self.assertEqual(page, 1)
                return current
            return archived_page_1 if page == 1 else archived_page_2

        with patch("municipio.adapters.moriles._token", return_value="public-token"), patch(
            "municipio.adapters.moriles._request_list", side_effect=fake_list
        ):
            result = read_moriles_board(session=object())

        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 3)
        self.assertEqual(len(result.anuncios), 10)
        self.assertEqual(result.anuncios[-1]["categoria"], "Deportes")
        self.assertEqual(len({record["id"] for record in result.anuncios}), 10)

    def test_failed_later_page_keeps_rows_and_marks_truncated(self):
        first = payload([item(str(i), f"Aviso {i}", "PLENO", "Mon Dec 01 10:00:00 CET 2026") for i in range(1, 9)], 9)
        empty_archive = payload([], 0)

        def fake_list(_session, _token_value, page, vigente):
            if vigente and page == 1:
                return first
            if vigente:
                raise requests.ConnectionError("temporary page failure")
            return empty_archive

        with patch("municipio.adapters.moriles._token", return_value="public-token"), patch(
            "municipio.adapters.moriles._request_list", side_effect=fake_list
        ):
            result = read_moriles_board(session=object())

        self.assertTrue(result.truncated)
        self.assertEqual(len(result.anuncios), 8)


if __name__ == "__main__":
    unittest.main()
