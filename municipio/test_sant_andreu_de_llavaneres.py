import unittest
from unittest.mock import patch

from municipio.adapters import sant_andreu_de_llavaneres as adapter


class SantAndreuDeLlavaneresAdapterTests(unittest.TestCase):
    def test_notice_parser_preserves_non_urbanism_category_and_explicit_date(self):
        payload = {"edictes": [{
            "id_edicte": "123", "titol": "Borsa de treball de la brigada",
            "descripcio": "Convocatòria de personal municipal.",
            "data_publicacio": "2026-12-04", "data_retirada": None,
            "classificacions": [
                {"concepte": "Matèries", "categoria": "Oferta pública de treball", "subcategoria": "Promoció interna", "tipus": 2},
                {"concepte": "Tipus de documents", "categoria": "Publicació", "subcategoria": "Anunci", "tipus": 1},
            ], "tags": ["ACTIU"],
        }]}
        [row] = adapter.parse_board_payload(payload)
        self.assertEqual(row["id"], "aoc-08197-123")
        self.assertEqual(row["categoria"], "Oferta pública de treball")
        self.assertEqual(row["procedimiento"], "Promoció interna")
        self.assertEqual(row["fecha_publicacion"], "2026-12-04")
        self.assertIn("idEdicte=123", row["url"])

    def test_read_anuncios_follows_all_api_pages(self):
        first = {"totalEdictes": 2, "edictes": [
            {"id_edicte": "1", "titol": "Anunci de contractació", "data_publicacio": "2026-01-02", "classificacions": []},
        ]}
        second = {"totalEdictes": 2, "edictes": [
            {"id_edicte": "2", "titol": "Aprovació d'una ordenança", "data_publicacio": "2026-01-01", "classificacions": []},
        ]}
        with patch.object(adapter, "_json", side_effect=[first, second]), patch.object(adapter, "_get", return_value=b"<ul><li class='fitxes'><div class='titol'><a href='fitxa.php?id=88'>Arxiu oficial</a></div></li></ul>"):
            result = adapter.SantAndreuDeLlavaneresAdapter("sant-andreu-de-llavaneres", {"page_size": 1}).read_anuncios(adapter.BOARD_URL)
        self.assertEqual([row["documento_id"] for row in result.anuncios], ["1", "2", "88"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)

    def test_archive_parser_keeps_archive_non_urbanism_notice_without_invented_date(self):
        html = """<ul><li class='fitxes'><div class='titol'><a href='fitxa.php?id=77'>Borsa de treball municipal</a></div><div class='sotstitol'>Bases de la convocatòria</div></li></ul>"""
        [row] = adapter.parse_archive_page(html)
        self.assertEqual(row["titulo"], "Borsa de treball municipal")
        self.assertEqual(row["descripcion"], "Bases de la convocatòria")
        self.assertIsNone(row["fecha_publicacion"])
        self.assertEqual(row["url"], "https://ajllavaneres.cat/fitxa.php?id=77")


if __name__ == "__main__":
    unittest.main()
