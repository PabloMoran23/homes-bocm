import unittest

from municipio.adapters.alfarras import merge_notice_sources, parse_archive, parse_planning, read_etauler
from municipio.gestiona_board import read_board


class AlfarrasAdapterTests(unittest.TestCase):
    def test_archive_includes_non_urbanism_notice(self):
        html = """
        <div class="znList"><ul>
          <li><a href="/wp-content/uploads/2026/10/ordenanca.pdf">Aprovació inicial de l'ordenança de convivència</a></li>
        </ul></div>
        """
        rows = parse_archive(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Aprovació inicial de l'ordenança de convivència")
        self.assertEqual(rows[0]["url_documento"], "https://ajuntamentalfarras.cat/wp-content/uploads/2026/10/ordenanca.pdf")
        self.assertTrue(rows[0]["id"].startswith("alfarras-archive-"))

    def test_planning_inventory_does_not_infer_dates(self):
        html = """
        <div class="zn_section_size">
          <div class="znList"><a href="/wp-content/uploads/plan.pdf">Document unitari</a></div>
        </div>
        """
        row = parse_planning(html)[0]
        self.assertEqual(row["codigo_ine"], "25013")
        self.assertNotIn("fecha_publicacion", row)
        self.assertIsNone(row["geometry"])

    def test_gestiona_board_reads_multiple_pages(self):
        page_one = '''
        <table><tr><td class="class_name"><a href="/preview-document/11111111-1111-4111-8111-111111111111">Anunci proves</a></td>
        <td class="class_description">Selecció de personal</td></tr></table>
        <a class="more_results" onclick="wicketAjaxGet('/page-two',null,null);">Més</a>
        '''
        page_two = '''
        <table><tr><td class="class_name"><a href="/preview-document/22222222-2222-4222-8222-222222222222">Edicte pressupostari</a></td>
        <td class="class_description">Exposició pública del pressupost</td></tr></table>
        '''
        requests = []

        def fake_fetch(request):
            requests.append(request.full_url)
            return page_one if len(requests) == 1 else page_two

        result = read_board("https://ajuntamentalfarras.eadministracio.cat/board/", fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {
            "11111111-1111-4111-8111-111111111111",
            "22222222-2222-4222-8222-222222222222",
        })

    def test_etauler_archive_paginates_and_keeps_source_dates(self):
        pages = {
            1: '<rss xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/"><channel><opensearch:totalResults>2</opensearch:totalResults><item><link>https://tauler.seu-e.cat/detall?idEns=2501380001&amp;idEdicte=10</link></item></channel></rss>',
            2: '<rss xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/"><channel><opensearch:totalResults>2</opensearch:totalResults><item><link>https://tauler.seu-e.cat/detall?idEns=2501380001&amp;idEdicte=11</link></item></channel></rss>',
        }
        visited = []

        def fake_text(url):
            visited.append(url)
            return pages[1] if "page=1" in url else pages[2]

        def fake_json(url):
            identifier = "10" if "/10?" in url else "11"
            return {
                "titol": f"Anunci {identifier}",
                "descripcio": "Exposició pública d'un pressupost municipal",
                "classificacions": [{"concepte": "Tipus", "categoria": "Publicació", "subcategoria": "Anunci"}],
                "data_publicacio": "02/12/2026",
                "data_retirada": None,
                "tags": ["ACTIU"],
                "documents": [],
            }

        rows, pages_read, truncated = read_etauler(fake_text, fake_json)
        self.assertEqual(pages_read, 2)
        self.assertEqual(len(visited), 2)
        self.assertEqual(len(rows), 2)
        self.assertFalse(truncated)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")
        self.assertIn("Anunci", rows[0]["categoria"])

    def test_exact_board_mirror_is_merged_without_losing_source_identity(self):
        rows = merge_notice_sources([
            [{"id": "gestiona-one", "fuente": "gestiona", "titulo": "pla_subvencions", "descripcion": "Pla Estratègic de subvencions 2026", "fecha_publicacion": "2025-12-27", "url": "https://example.test/one"}],
            [{"id": "etauler-one", "fuente": "etauler_aoc", "titulo": "Pla Estratègic de subvencions 2026", "fecha_publicacion": "2025-12-27", "url": "https://example.test/two", "categoria": "Publicació"}],
        ])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "gestiona-one")
        self.assertEqual(rows[0]["origen_fuente"], "gestiona")
        self.assertEqual(rows[0]["mirror_sources"], ["etauler_aoc"])
        self.assertEqual(rows[0]["categoria"], "Publicació")


if __name__ == "__main__":
    unittest.main()
