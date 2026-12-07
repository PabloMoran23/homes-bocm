import unittest

from municipio.adapters.luceni import parse_posts, read_sources
from municipio.gestiona_board import BoardResult


def post(post_id, title, published, description, attachment=None):
    links = f'<a href="{attachment}">Documento</a>' if attachment else ""
    return {
        "id": post_id,
        "date": published + "T10:30:00",
        "link": f"https://luceni.net/aviso-{post_id}/",
        "title": {"rendered": title},
        "excerpt": {"rendered": f"<p>{description}</p>"},
        "content": {"rendered": f"<p>{description}</p>{links}"},
        "_embedded": {"wp:term": [[{"taxonomy": "category", "name": "Tablón Municipal"}]]},
    }


class LuceniAdapterTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_source_metadata(self):
        rows = parse_posts([post(77, "Aviso de vacunación", "2026-03-02", "Cita en el centro de salud.")])
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["id"], "luceni-wp-77")
        self.assertEqual(row["fecha_publicacion"], "2026-03-02")
        self.assertEqual(row["categoria"], "Tablón Municipal")
        self.assertEqual(row["descripcion"], "Cita en el centro de salud.")
        self.assertEqual(row["url"], "https://luceni.net/aviso-77/")

    def test_parser_prefers_full_published_body_over_excerpt(self):
        item = post(79, "Convocatoria", "2026-03-03", "Texto breve.")
        item["content"] = {"rendered": "<p>Texto completo con condiciones.</p>"}
        self.assertEqual(parse_posts([item])[0]["descripcion"], "Texto completo con condiciones.")

    def test_parser_uses_published_content_heading_when_post_title_is_blank(self):
        item = post(78, "", "2025-08-08", "Información sobre tickets.")
        item["title"] = {"rendered": ""}
        item["content"] = {"rendered": "<h2>Información de las fiestas</h2><p>Tickets disponibles.</p>"}
        self.assertEqual(parse_posts([item])[0]["titulo"], "Información de las fiestas")

    def test_reads_all_pages_and_deduplicates_union(self):
        pages = {
            1: [post(101, "Aviso de empleo", "2026-05-01", "Convocatoria de personal.", "https://luceni.net/files/convocatoria.pdf")],
            2: [post(102, "Fiestas patronales", "2026-05-03", "Programa y horarios.")],
        }
        visited = []

        def fake_json(url):
            from urllib.parse import parse_qs, urlparse

            page = int(parse_qs(urlparse(url).query)["page"][0])
            visited.append(page)
            return pages[page], {"X-WP-TotalPages": "2", "X-WP-Total": "2"}

        def empty_board(url):
            self.assertEqual(url, "https://luceni.sedelectronica.es/board/")
            return BoardResult(url, [], 0, False)

        result = read_sources("https://luceni.sedelectronica.es/board/", fetch_json=fake_json, board_reader=empty_board)
        self.assertEqual(visited, [1, 2])
        self.assertFalse(result.truncated)
        self.assertEqual([row["id"] for row in result.anuncios], ["luceni-wp-101", "luceni-wp-102"])
        self.assertEqual(result.anuncios[0]["adjuntos"], ["https://luceni.net/files/convocatoria.pdf"])

    def test_empty_archive_requires_explicit_total_confirmation(self):
        def empty_json(url):
            return [], {"X-WP-TotalPages": "0", "X-WP-Total": "0"}

        def empty_board(url):
            return BoardResult(url, [], 0, False)

        result = read_sources("https://luceni.sedelectronica.es/board/", fetch_json=empty_json, board_reader=empty_board)
        self.assertEqual(result.anuncios, [])
        self.assertFalse(result.truncated)

        def unconfirmed_empty(url):
            return [], {}

        result = read_sources("https://luceni.sedelectronica.es/board/", fetch_json=unconfirmed_empty, board_reader=empty_board)
        self.assertTrue(result.truncated)

    def test_deduplicates_an_official_mirror_item(self):
        item = post(201, "Aviso de empleo", "2026-05-01", "Convocatoria de personal.")

        def fake_json(url):
            return [item], {"X-WP-TotalPages": "1", "X-WP-Total": "1"}

        def mirrored_board(url):
            return BoardResult(url, [{
                "id": "gestiona-201",
                "fuente": "gestiona",
                "titulo": " AVISO DE EMPLEO ",
                "fecha_publicacion": "2026-05-01",
            }], 0, False)

        result = read_sources("https://luceni.sedelectronica.es/board/", fetch_json=fake_json, board_reader=mirrored_board)
        self.assertEqual(len(result.anuncios), 1)


if __name__ == "__main__":
    unittest.main()
