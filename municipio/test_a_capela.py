import unittest
from unittest.mock import patch

from municipio.adapters.a_capela import ACapelaAyuntamientoAdapter, ARCHIVES, BOARD_URL, _post_record
from municipio.gestiona_board import BoardResult


class ACapelaAdapterTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_and_original_metadata(self):
        adapter = ACapelaAyuntamientoAdapter("a-capela")
        post = {
            "id": 88,
            "link": "https://concellodacapela.es/aviso-proteccion-civil/",
            "date": "2026-02-03T11:00:00",
            "title": {"rendered": "Aviso de protección civil"},
            "content": {"rendered": '<p>Peche temporal da estrada.</p><a href="https://concellodacapela.es/wp-content/uploads/aviso.pdf">PDF</a>'},
            "excerpt": {"rendered": ""},
            "_embedded": {"wp:term": [[{"taxonomy": "category", "name": "Bandos municipais"}, {"taxonomy": "category", "name": "Consulta pública"}]]},
        }
        row = _post_record(post, "Bandos municipais")
        self.assertEqual(row["titulo"], "Aviso de protección civil")
        self.assertEqual(row["fecha_publicacion"], "2026-02-03")
        self.assertEqual(row["categoria"], "Bandos municipais")
        self.assertEqual(row["categorias_originales"], ["Bandos municipais", "Consulta pública"])
        self.assertEqual(row["descripcion"], "Peche temporal da estrada. PDF")
        self.assertEqual(row["adjuntos"], ["https://concellodacapela.es/wp-content/uploads/aviso.pdf"])
        self.assertTrue(row["id"].startswith("acapela-web-88"))

    def test_reads_all_pages_and_unions_board_with_archive_records(self):
        adapter = ACapelaAyuntamientoAdapter("a-capela")
        queried = []

        def fake_json(url):
            queried.append(url)
            category_id = int(url.split("categories=")[1].split("&")[0])
            page = int(url.split("&page=")[1].split("&")[0])
            if category_id == 95:
                pages = 2
                post_id = page
                title = f"Bando {page}"
            else:
                pages = 1
                post_id = category_id
                title = f"Publicación {category_id}"
            post = {
                "id": post_id,
                "link": f"https://concellodacapela.es/post-{post_id}/",
                "date": "2026-01-02T00:00:00",
                "title": {"rendered": title},
                "content": {"rendered": "<p>Texto</p>"},
                "excerpt": {"rendered": ""},
            }
            return [post], {"X-WP-TotalPages": str(pages)}

        fake_board = BoardResult(BOARD_URL, [{"id": "gestiona-board-1", "titulo": "Publicación de pleno", "url": "https://concellodacapela.sedelectronica.gal/preview-document/1"}], 3, False)
        with patch("municipio.adapters.a_capela.read_board", return_value=fake_board):
            adapter._get_json = fake_json
            result = adapter.read_anuncios(BOARD_URL)

        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 6)  # 1 board + 2 page 95 + three archive sources
        self.assertEqual(result.clicks, 8)  # 3 Gestiona clicks + 5 API pages (95 has two)
        self.assertEqual(sum("page=2" in url for url in queried), 1)
        self.assertIn("Bando 2", [row["titulo"] for row in result.anuncios])
        self.assertIn("Publicación de pleno", [row["titulo"] for row in result.anuncios])
        self.assertEqual(len({row["id"] for row in result.anuncios}), 6)
        self.assertEqual(len(queried), len(ARCHIVES) + 1)


if __name__ == "__main__":
    unittest.main()
