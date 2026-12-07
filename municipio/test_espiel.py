from __future__ import annotations

import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from municipio.adapters import espiel
from municipio.adapters.espiel import EspielAyuntamientoAdapter


def payload(rows, total, included=()):
    return {"data": rows, "included": list(included), "meta": {"totalCount": total}}


def notice(doc_id: str, title: str, category: str, date: str):
    return {
        "type": "anuncios", "id": doc_id,
        "attributes": {"titulo": title, "descripcion": "Texto íntegro del anuncio", "categoria": category,
                       "emitidoPor": "AYUNTAMIENTO DE ESPIEL", "fecha": date},
        "relationships": {"documentosAnuncio": {"data": [{"type": "documentos", "id": doc_id + "6"}]}},
    }


class EspielBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        board = EspielAyuntamientoAdapter("espiel")
        page_url = "https://espiel-ofvirtual.e-admin.es/apisolicitador/secureApp/tablon/anuncios?pNumPag=1"
        row = notice("52004", "Adjudicación de adquisición", "Actividad económico-financiera", "Thu Nov 05 12:39:05 CET 2026")
        parsed = espiel._records(payload([row], 1, [{"type": "documentos", "id": "520046",
                                                    "attributes": {"documento": "anuncio.pdf"}}]), page_url, False)[0]
        self.assertEqual("espiel-edict-52004", parsed["id"])
        self.assertEqual("Actividad económico-financiera", parsed["categoria_original"])
        self.assertEqual("2026-11-05", parsed["fecha_publicacion"])
        self.assertEqual("https://sede.eprinsa.es/espiel/tablon-de-edictos/edicto/52004", parsed["url"])
        self.assertEqual("https://espiel-ofvirtual.e-admin.es/apisolicitador/secureApp/tablon/documento/520046",
                         parsed["documentos"][0]["url"])

    def test_reads_both_lists_and_all_pages(self):
        current = [notice("100", "Aviso actual", "Servicios", "Thu Nov 05 12:39:05 CET 2026")]
        old_page_1 = [notice("200", "Bases de empleo", "Empleo", "Tue Nov 24 09:16:47 CET 2026"),
                      notice("201", "Ordenanza", "Normativa", "Tue Nov 24 09:16:47 CET 2026")]
        old_page_2 = [notice("202", "Subvención", "Subvenciones", "Tue Nov 24 09:16:47 CET 2026")]
        responses = {("S", 1): payload(current, 1), ("N", 1): payload(old_page_1, 3),
                     ("N", 2): payload(old_page_2, 3)}
        seen = []

        def fake_read(url, **kwargs):
            query = parse_qs(urlparse(url).query)
            state, page = query["pVigentes"][0], int(query["pNumPag"][0])
            seen.append((state, page))
            return responses[(state, page)]

        board = EspielAyuntamientoAdapter("espiel")
        with patch.object(board, "_anonymous_token", return_value="public-test-token"), \
             patch.object(espiel, "_read_json", side_effect=fake_read), \
             patch.object(espiel, "PAGE_SIZE", 2):
            result = board.read_anuncios("https://sede.eprinsa.es/espiel/tablon-de-edictos")

        self.assertEqual([("S", 1), ("N", 1), ("N", 2)], seen)
        self.assertEqual(3, result.clicks)
        self.assertFalse(result.truncated)
        self.assertEqual({"espiel-edict-100", "espiel-edict-200", "espiel-edict-201", "espiel-edict-202"},
                         {row["id"] for row in result.anuncios})
        self.assertTrue(next(row for row in result.anuncios if row["id"] == "espiel-edict-200")["archivo"])


if __name__ == "__main__":
    unittest.main()
