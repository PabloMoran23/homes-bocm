import unittest

from municipio.adapters.torrenueva_costa import (
    API_ROOT,
    WEB_BOARD_URL,
    TorrenuevaCostaAyuntamientoAdapter,
    parse_board_page,
)


class Response:
    def __init__(self, *, text="", payload=None, headers=None):
        self.text = text
        self.payload = payload
        self.headers = headers or {}

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def archive_post(post_id, title, *, date="2026-03-01T10:00:00", content=""):
    return {
        "id": post_id,
        "date": date,
        "link": f"https://www.torrenuevacosta.org/2026/03/01/{post_id}/",
        "title": {"rendered": title},
        "excerpt": {"rendered": ""},
        "content": {"rendered": content},
        "categories": [29],
    }


class TorrenuevaCostaTests(unittest.TestCase):
    def test_board_parser_keeps_non_urbanism_notice_and_documented_date(self):
        page = """
        <div class="post post-123 post type-post category-tablon-de-anuncios">
          <h3><a href="https://www.torrenuevacosta.org/2026/03/01/corte-agua/">AVISO DE CORTE DE AGUA</a></h3>
          <p class="meta"><span class="post-date">1 de marzo de 2026<span>|</span></span></p>
          <p class="teaser">Interrupción temporal del suministro.</p>
        </div>
        """
        [notice] = parse_board_page(page)
        self.assertEqual(notice["titulo"], "AVISO DE CORTE DE AGUA")
        self.assertEqual(notice["fecha_publicacion"], "2026-03-01")
        self.assertEqual(notice["categoria"], "Tablón de anuncios")
        self.assertEqual(notice["documento_id"], "123")

    def test_read_anuncios_follows_all_archive_pages_and_deduplicates(self):
        board = """
        <div class="post post-1 category-tablon-de-anuncios"><h3>
          <a href="https://www.torrenuevacosta.org/2026/03/01/aviso/">AVISO DE SERVICIO</a>
        </h3><p class="post-date">1 de marzo de 2026|</p></div>
        """
        cat_url = f"{API_ROOT}/categories?slug=tablon-de-anuncios"
        page1_url = (f"{API_ROOT}/posts?categories=29&per_page=100&page=1"
                     "&_fields=id,date,link,title,excerpt,content,categories")
        page2_url = (f"{API_ROOT}/posts?categories=29&per_page=100&page=2"
                     "&_fields=id,date,link,title,excerpt,content,categories")
        responses = {
            WEB_BOARD_URL: Response(text=board),
            cat_url: Response(payload=[{"id": 29, "slug": "tablon-de-anuncios", "count": 3}]),
            page1_url: Response(payload=[
                archive_post(1, "AVISO DE SERVICIO"),
                archive_post(2, "ACTA DE PLENO", content='<a href="/wp-content/uploads/acta.pdf">Acta</a>'),
            ], headers={"X-WP-TotalPages": "2"}),
            page2_url: Response(payload=[archive_post(3, "ANUNCIO DE EMPLEO")],
                                headers={"X-WP-TotalPages": "2"}),
        }

        def fetch(url):
            if url not in responses:
                raise AssertionError(f"Unexpected source request: {url}")
            return responses[url]

        adapter = TorrenuevaCostaAyuntamientoAdapter(slug="torrenueva-costa")
        result = adapter.read_anuncios(WEB_BOARD_URL, fetch=fetch)
        self.assertTrue(result.truncated)
        self.assertEqual(result.clicks, 4)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"1", "2", "3"})
        rows = {row["documento_id"]: row for row in result.anuncios}
        self.assertEqual(rows["2"]["adjuntos"][0]["url"],
                         "https://www.torrenuevacosta.org/wp-content/uploads/acta.pdf")
        self.assertEqual(rows["3"]["categoria"], "Tablón de anuncios")

    def test_rejects_the_torrenueva_ciudad_real_board(self):
        adapter = TorrenuevaCostaAyuntamientoAdapter(slug="torrenueva-costa")

        def unexpected_fetch(url):
            self.fail(f"Unexpected source request: {url}")

        with self.assertRaisesRegex(ValueError, "Torrenueva Costa"):
            adapter.read_anuncios("https://torrenueva.sedelectronica.es/board/", fetch=unexpected_fetch)


if __name__ == "__main__":
    unittest.main()
