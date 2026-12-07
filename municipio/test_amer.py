import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.amer import BOARD_URL, PROJECTS_URL, parse_notice, parse_page, parse_projects, read_board


class AmerParserTests(unittest.TestCase):
    def test_non_urbanism_notice_keeps_original_metadata(self):
        notice = parse_notice({
            "id_edicte": "1700780001_123", "titol": "Convocatòria d'ajuts culturals",
            "descripcio": "Expedient: X2026000012\nAjuts per a entitats locals.",
            "data_publicacio": "2026-03-05", "data_retirada": "2026-03-20",
            "tags": ["ACTIU"], "classificacions": [
                {"concepte": "Matèries", "categoria": "Subvencions", "subcategoria": "Cultura", "tipus": 2},
                {"concepte": "Procedència", "categoria": "Interna", "subcategoria": "Àrea de Serveis", "tipus": 3}],
        })
        self.assertEqual(notice["titulo"], "Convocatòria d'ajuts culturals")
        self.assertEqual(notice["categoria"], "Subvencions / Cultura | Interna / Àrea de Serveis")
        self.assertEqual(notice["procedimiento"], "Interna / Àrea de Serveis")
        self.assertEqual(notice["expediente"], "X2026000012")
        self.assertEqual(notice["fecha_publicacion"], "2026-03-05")
        self.assertTrue(notice["url"].startswith("https://"))

    def test_paginates_and_deduplicates(self):
        payloads = {
            0: {"totalPages": 2, "currentPage": 0, "edictes": [{"id_edicte": "e1", "titol": "Uno"}]},
            1: {"totalPages": 2, "currentPage": 1, "edictes": [{"id_edicte": "e2", "titol": "Dos"}, {"id_edicte": "e1", "titol": "Uno"}]},
        }
        def fetch(url):
            import urllib.parse
            page = int(urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["page"][0])
            return json.dumps(payloads[page]).encode()
        result = read_board(BOARD_URL, fetch=fetch)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)

    def test_page_parser_preserves_source_dates_and_id(self):
        records, pages, current = parse_page({"totalPages": 3, "currentPage": 2, "edictes": [
            {"id_edicte": "abc", "titol": "Avis", "data_publicacio": "2025-01-02"}]})
        self.assertEqual((pages, current), (3, 2))
        self.assertEqual(records[0]["id"], "amer-etauler-abc")
        self.assertEqual(records[0]["fecha_publicacion"], "2025-01-02")

    def test_failed_middle_page_returns_partial_and_truncated(self):
        def fetch(url):
            import urllib.parse
            page = int(urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["page"][0])
            if page == 1:
                raise OSError("temporary failure")
            return json.dumps({"totalPages": 3, "currentPage": page, "edictes": [
                {"id_edicte": f"e{page}", "titol": "Avís"}]}).encode()
        result = read_board(BOARD_URL, fetch=fetch)
        self.assertEqual([x["documento_id"] for x in result.anuncios], ["e0"])
        self.assertTrue(result.truncated)

    def test_official_approved_projects_page(self):
        html = f'''<h1>Projectes Aprovats Definitivament</h1><ul>
        <li>Projecte constructiu de sanejament <a href="/documents/abc.pdf">ENLLAÇ</a></li>
        <li>Estudi de seguretat i salut <a href="/documents/def.pdf">PDF</a></li>
        <li>Contractació municipal</li></ul>'''
        rows = parse_projects(html)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["url"], PROJECTS_URL)
        self.assertEqual(rows[0]["url_documento"], "https://seu-e.cat/documents/abc.pdf")
        self.assertIsNone(rows[0]["fecha_aprob"])


if __name__ == "__main__":
    unittest.main()
