import json
import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.mont_ras import BOARD, ENS, parse_municipal_bop_mirror, parse_notice_page, parse_seue_archive, read_board


class MontRasBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_keeps_original_category_and_procedure(self):
        summary = {
            "id_edicte": f"{ENS}_12345",
            "titol": "Bases reguladores de la borsa de treball",
            "descripcio": "Convocatòria pública de personal",
            "data_publicacio": "2026-11-04",
            "data_retirada": None,
            "classificacions": [
                {"concepte": "Matèries", "categoria": "Recursos Humans", "subcategoria": "Dotació de personal"},
                {"concepte": "Tipus de Document", "categoria": "Publicació", "subcategoria": "Anunci"},
            ],
        }
        payload = {"totalEdictes": 1, "totalPages": 1, "edictes": [summary]}
        self.assertEqual(parse_notice_page(payload)[0], [summary])
        result = read_board(BOARD, fetch=lambda _url: json.dumps(payload).encode(), enrich=False, include_archive=False)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["categoria"], "Recursos Humans / Dotació de personal")
        self.assertEqual(notice["procedimiento"], "Publicació / Anunci")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-04")

    def test_reads_all_pages_and_deduplicates(self):
        rows = [
            {"id_edicte": f"{ENS}_{n}", "titol": f"Notice {n}", "data_publicacio": "2026-01-01"}
            for n in range(101)
        ]
        visited = []

        def fake_fetch(url):
            query = parse_qs(urlparse(url).query)
            page = int(query["page"][0])
            visited.append(page)
            selected = rows[page * 100:(page + 1) * 100]
            return json.dumps({"totalEdictes": 101, "totalPages": 2, "edictes": selected}).encode()

        result = read_board(BOARD, fetch=fake_fetch, enrich=False, include_archive=False)
        self.assertEqual(visited, [0, 1])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 101)
        self.assertEqual(len({record["id"] for record in result.anuncios}), 101)

    def test_repeated_page_reports_truncated(self):
        rows = [{"id_edicte": f"{ENS}_123", "titol": "Avís"}]

        def fake_fetch(url):
            page = parse_qs(urlparse(url).query)["page"][0]
            # A broken server ignores page and repeats page 0 while claiming more.
            return json.dumps({"totalEdictes": 2, "totalPages": 2, "edictes": rows}).encode()

        result = read_board(BOARD, fetch=fake_fetch, enrich=False, include_archive=False)
        self.assertTrue(result.truncated)
        self.assertEqual(len(result.anuncios), 1)

    def test_historic_archive_keeps_older_non_board_mirror_items(self):
        html = '''<table><thead><tr><th>Data publicació efectiva</th><th>Títol</th>
        <th>Descripció</th><th>Enllaç</th><th>Paraules clau</th><th>Data retirada efectiva</th>
        <th>Número expedient</th><th>Extern</th><th>Codi ens origen</th><th>Nom ens origen</th></tr></thead>
        <tbody><tr><td>16-03-2021</td><td>Aprovació Pressupost</td>
        <td><a href="/documents/abc.pdf">Edicte pressupost</a></td><td></td><td></td>
        <td></td><td>X20210001</td><td>No</td><td></td><td>AJUNTAMENT DE MONT-RAS</td></tr></tbody></table>'''
        rows = parse_seue_archive(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2021-03-16")
        self.assertEqual(rows[0]["expediente"], "X20210001")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://seu-e.cat/documents/abc.pdf")

    def test_ddgi_municipal_mirror_preserves_bop_and_document_ids(self):
        html = '''<div class="hungryfeed_items"><div class="hungryfeed_item">
        <div class="hungryfeed_item_title"><a href="https://ssl4.ddgi.cat/bopV1/pdf/2026/231/2026231010380.pdf">AJUNTAMENT DE MONT-RAS - Aprovació inicial del pressupost</a></div>
        <div class="hungryfeed_item_description">Exercici: 2026 Bop: 231-0 Edicte: 10380 AJUNTAMENT DE MONT-RAS</div>
        </div></div>'''
        rows = parse_municipal_bop_mirror(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["numero_bop"], "2026-231-0")
        self.assertEqual(rows[0]["bop_edict_id"], "10380")
        self.assertTrue(rows[0]["url"].endswith("2026231010380.pdf"))


if __name__ == "__main__":
    unittest.main()
