from __future__ import annotations

import unittest

from municipio.adapters.puigpelat import (
    ARCHIVE_URL,
    BOARD_URL,
    PuigpelatAyuntamientoAdapter,
    parse_archive,
    parse_edictes,
)


class PuigpelatParserTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_original_category(self):
        rows = parse_edictes({"edictes": [{
            "id_edicte": "123", "titol": "Borsa de treball", "descripcio": "Convocatòria",
            "data_publicacio": "2026-02-03", "data_retirada": "2026-02-20",
            "classificacions": [{"concepte": "Matèries", "categoria": "Recursos Humans", "subcategoria": "Dotació de personal", "tipus": 2}],
            "tags": ["ACTIU"],
        }]})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Borsa de treball")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-02-03")
        self.assertIn("Matèries / Recursos Humans / Dotació de personal", rows[0]["categoria"])

    def test_parses_municipal_archive_table(self):
        html = """<table><thead><tr><th>Data publicació efectiva</th><th>Títol</th><th>Descripció</th><th>Enllaç</th><th>Paraules clau</th><th>Data retirada efectiva</th><th>Número expedient</th></tr></thead>
        <tbody><tr><td>04-12-2025</td><td>Avís municipal</td><td>Informació</td><td><a href="/documents/1/0/avís.pdf">PDF</a></td><td></td><td>28-01-2026</td><td>EXP-9</td></tr></tbody></table>"""
        rows = parse_archive(html, ARCHIVE_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-12-04")
        self.assertEqual(rows[0]["fecha_fin"], "2026-01-28")
        self.assertEqual(rows[0]["expediente"], "EXP-9")
        self.assertTrue(rows[0]["adjuntos"][0]["url"].startswith("https://seu-e.cat/"))

    def test_static_archive_article_keeps_its_title_without_page_chrome(self):
        html = """<div class="journal-content-article"><div>Aprovació inicial del planejament municipal
        <ul><li><a href="/documents/1/2/anunci.pdf">Descarrega anunci.pdf</a></li></ul>
        Actualització: 10/05/2023 | Font: Propi ens</div></div>"""
        rows = parse_archive(html, ARCHIVE_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Aprovació inicial del planejament municipal")

    def test_read_anuncios_follows_all_api_pages(self):
        class FakeAdapter(PuigpelatAyuntamientoAdapter):
            def __init__(self):
                super().__init__("puigpelat")
                self.pages = []

            def _request_json(self, url, *, data=None):
                if "/api/edictes/" in url:
                    return {"documents": [], "adjunts": []}
                page = int(url.split("page=")[1].split("&", 1)[0])
                self.pages.append(page)
                rows = [
                    {"id_edicte": "1", "titol": "Acord del ple", "descripcio": "Govern municipal", "data_publicacio": "2026-05-01", "classificacions": []},
                    {"id_edicte": "2", "titol": "Borsa de treball", "descripcio": "Procés selectiu", "data_publicacio": "2026-05-02", "classificacions": [{"concepte": "Matèries", "categoria": "Recursos Humans"}]},
                ]
                selected = rows[page:page + 1]
                return {"totalEdictes": 2, "edictes": selected}

            def _request_text(self, url):
                self.assert_archive_url = url
                return "<html></html>"

        adapter = FakeAdapter()
        result = adapter.read_anuncios(BOARD_URL)
        self.assertEqual(adapter.pages, [0, 1])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertIn("Borsa de treball", [row["titulo"] for row in result.anuncios])
        self.assertEqual(adapter.assert_archive_url, ARCHIVE_URL)


if __name__ == "__main__":
    unittest.main()
