import json
import unittest
from email.message import Message
from urllib.request import Request

from municipio.adapters.fitero import FiteroAyuntamientoAdapter


def post(post_id, title, *, category=45, date="2026-03-04T10:00:00", content=""):
    return {
        "id": post_id,
        "date": date,
        "link": f"https://fitero.es/aviso-{post_id}/",
        "title": {"rendered": title},
        "content": {"rendered": content},
        "excerpt": {"rendered": ""},
        "categories": [category],
    }


class FiteroAdapterTests(unittest.TestCase):
    def test_paginates_entire_archive_and_keeps_non_urban_notice(self):
        first = post(10, "Bando de cortes de agua", content='<p>Información vecinal</p><a href="/uploads/bando.pdf">PDF</a>')
        second = post(11, "Resolución de ayudas", category=46, date="2026-03-05T12:15:00")
        calls = []

        def fetch(request: Request):
            url = request.full_url
            calls.append(url)
            headers = Message()
            if "/categories?slug=tablon" in url:
                return json.dumps([{"id": 45, "slug": "tablon", "name": "Tablón"}], ensure_ascii=False).encode(), headers
            if "/posts?categories=45" in url:
                page = int(url.split("&page=")[1].split("&")[0])
                headers["X-WP-TotalPages"] = "2"
                rows = [first] if page == 1 else [second]
                return json.dumps(rows).encode(), headers
            if url.endswith("/tablon/"):
                return b'<div class="list-item post-10 type-post"></div><div class="post-99 type-post"></div><div class="post-100 type-page"></div>', headers
            if url.endswith("/posts/99"):
                return json.dumps(post(99, "Inscripción taller cultural", category=46)).encode(), headers
            if "/categories?include=" in url:
                return b'[{"id":46,"name":"Ayudas y cultura"}]', headers
            raise AssertionError(f"Unexpected URL: {url}")

        adapter = FiteroAyuntamientoAdapter("fitero")
        result = adapter._read("https://fitero.es/category/tablon/", fetch=fetch)

        self.assertFalse(result.truncated)
        self.assertEqual(adapter.last_capture["archive_pages"], 2)
        self.assertIn("https://fitero.es/wp-json/wp/v2/posts?categories=45&per_page=100&page=2&_fields=id,date,link,title,content,excerpt,categories", calls)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"10", "11", "99"})
        bando = next(row for row in result.anuncios if row["documento_id"] == "10")
        self.assertEqual(bando["titulo"], "Bando de cortes de agua")
        self.assertEqual(bando["fecha_publicacion"], "2026-03-04")
        self.assertEqual(bando["adjuntos"], ["https://fitero.es/uploads/bando.pdf"])
        self.assertEqual(bando["categoria"], "Tablón")
        self.assertEqual(len({row["id"] for row in result.anuncios}), 3)

    def test_failed_archive_page_marks_union_truncated(self):
        calls = 0

        def fetch(request: Request):
            nonlocal calls
            calls += 1
            url = request.full_url
            headers = Message()
            if "/categories?slug=tablon" in url:
                return json.dumps([{"id": 45, "slug": "tablon", "name": "Tablón"}], ensure_ascii=False).encode(), headers
            if "/posts?categories=45" in url:
                if "page=2" in url:
                    raise OSError("temporary page failure")
                headers["X-WP-TotalPages"] = "2"
                return json.dumps([post(10, "Bando")]).encode(), headers
            if url.endswith("/tablon/"):
                return b'<div class="post-10 type-post"></div>', headers
            raise AssertionError(url)

        result = FiteroAyuntamientoAdapter("fitero")._read("https://fitero.es/category/tablon/", fetch=fetch)
        self.assertTrue(result.truncated)
        self.assertEqual(len(result.anuncios), 1)


if __name__ == "__main__":
    unittest.main()
