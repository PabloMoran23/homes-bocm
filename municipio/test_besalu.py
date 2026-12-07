import json
import unittest
from unittest.mock import patch

from municipio.adapters.besalu import (
    BOARD_URL,
    BesaluAyuntamientoAdapter,
    parse_archive,
    parse_notice_page,
    parse_planning_page,
)


class BesaluAdapterTests(unittest.TestCase):
    @staticmethod
    def notice(identifier, title, pub_date="2026-03-04", category="Organismes municipals"):
        return {
            "id_edicte": identifier,
            "titol": title,
            "descripcio": title + " descripción",
            "data_publicacio": pub_date,
            "data_retirada": "2026-03-25",
            "classificacions": [{"concepte": "Procedència", "categoria": category}],
            "tags": ["ACTIU"],
        }

    def test_notice_parser_preserves_non_urbanism_notices_and_dates(self):
        payload = {"totalEdictes": 1, "edictes": [self.notice("1701950006_1", "CENS ELECTORAL - EXPOSICIÓ PÚBLICA")]}
        rows = parse_notice_page(payload, 1)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["titulo"], "CENS ELECTORAL - EXPOSICIÓ PÚBLICA")
        self.assertEqual(row["fecha_publicacion"], "2026-03-04")
        self.assertEqual(row["fecha_fin"], "2026-03-25")
        self.assertEqual(row["categoria"], "Organismes municipals")
        self.assertIn("/edictes/1701950006_1?", row["url"])

    def test_read_anuncios_follows_all_pages_and_deduplicates_union(self):
        first = {"totalEdictes": 2, "edictes": [self.notice("1701950006_1", "BANDO DE FIESTAS") ]}
        second = {"totalEdictes": 2, "edictes": [self.notice("1701950006_2", "ANUNCIO DE EMPLEO") ]}
        archive = '<div class="entry-content"><p><strong>09-03-2018</strong></p><p><a href="https://besalu.cat/media/archivo.pdf">Anuncio histórico</a></p></div>'
        visited = []

        def fake_get(url):
            visited.append(url)
            if "/api/edictes?" in url:
                page = int(url.rsplit("page=", 1)[1])
                return json.dumps(first if page == 0 else second).encode()
            if "/api/edictes/" in url:
                return json.dumps({"descripcio": "Detalle", "classificacions": [], "documents": [], "adjunts": []}).encode()
            if "edictes/" in url:
                return archive.encode()
            raise AssertionError(url)

        adapter = BesaluAyuntamientoAdapter("besalu", {"request_delay_s": 0})
        with patch("municipio.adapters.besalu._get_bytes", side_effect=fake_get):
            result = adapter.read_anuncios(BOARD_URL)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 2)
        self.assertEqual(len(result.anuncios), 3)
        self.assertIn("page=1", " ".join(visited))
        titles = {row["titulo"] for row in result.anuncios}
        self.assertEqual(titles, {"BANDO DE FIESTAS", "ANUNCIO DE EMPLEO", "Anuncio histórico"})

    def test_archive_parser_keeps_legacy_documents_and_date(self):
        html = '''<div class="entry-content"><p><strong>23-02-2018</strong></p>
        <p><a href="/media/decret.pdf">DECRET 15-2018 convocatòria mesa</a></p>
        <p>RESULTAT PROVES DE SELECCIÓ DE PERSONAL</p></div>'''
        rows = parse_archive(html)
        self.assertEqual(len(rows), 2)
        linked = next(row for row in rows if row["url"].endswith("decret.pdf"))
        text_only = next(row for row in rows if row["descripcion"])
        self.assertEqual(linked["fecha_publicacion"], "2018-02-23")
        self.assertEqual(linked["url"], "https://besalu.cat/media/decret.pdf")
        self.assertEqual(text_only["titulo"], "RESULTAT PROVES DE SELECCIÓ DE PERSONAL")
        self.assertEqual(text_only["fecha_publicacion"], "2018-02-23")

    def test_planning_inventory_has_stable_document_records(self):
        html = '''<main><ul><li class="item-accordion">
        <a class="item-accordion-title">Pla d’ordenació urbanística municipal (POUM)</a>
        <div class="item-accordion-content"><a href="https://example.org/plan.pdf">Edicte d’aprovació inicial</a></div>
        </li><li class="item-accordion"><a class="item-accordion-title">Pla Especial</a>
        <div class="item-accordion-content"><a href="https://example.org/other.pdf">Unrelated section</a></div>
        </li></ul></main>'''
        rows = parse_planning_page(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Edicte d’aprovació inicial")
        self.assertEqual(rows[0]["url_documento"], "https://example.org/plan.pdf")
        self.assertIsNone(rows[0]["fecha_publicacion"])


if __name__ == "__main__":
    unittest.main()
