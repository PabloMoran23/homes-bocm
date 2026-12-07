import unittest

from municipio.adapters.meira import (
    ARCHIVE,
    MeiraAyuntamientoAdapter,
    parse_wordpress_posts,
    read_wordpress_archive,
)


class FakeResponse:
    def __init__(self, payload, total_pages=1):
        self.payload = payload
        self.headers = {"X-WP-TotalPages": str(total_pages)}

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def post(post_id, title, *, category=7):
    return {
        "id": post_id,
        "date": "2026-03-04T10:00:00",
        "link": f"https://concellodemeira.com/aviso-{post_id}/",
        "title": {"rendered": title},
        "excerpt": {"rendered": "Resumo"},
        "content": {"rendered": '<p>Texto completo</p><a href="/wp-content/uploads/base.pdf">Bases</a>'},
        "categories": [category],
    }


class MeiraTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_source_metadata(self):
        records = MeiraAyuntamientoAdapter.parse_planning_inventory(
            '<table><tr><td>27029</td><td>Meira</td><td>Plan general de ordenación urbana</td>'
            '<td>1977-12-29</td><td>Planeamiento general no adaptado a la LOUG</td></tr></table>'
        )
        self.assertEqual(len(records), 1)
        archive = [post(3, "Oferta de emprego auxiliar administrativo")]
        rows = parse_wordpress_posts(archive, {7: "Tablon de anuncios"})
        self.assertEqual(rows[0]["titulo"], "Oferta de emprego auxiliar administrativo")
        self.assertEqual(rows[0]["categoria"], "Tablon de anuncios")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://concellodemeira.com/wp-content/uploads/base.pdf")

    def test_archive_paginates_and_keeps_all_subjects(self):
        calls = []

        def fake_fetch(url):
            calls.append(url)
            if "/categories?slug=" in url:
                return FakeResponse([{"id": 7, "name": "Tablon de anuncios"}])
            if "/categories?per_page=" in url:
                return FakeResponse([{"id": 7, "name": "Tablon de anuncios"}])
            if "&page=1&" in url:
                return FakeResponse([post(11, "Aprobación inicial dunha ordenanza")], total_pages=2)
            if "&page=2&" in url:
                return FakeResponse([post(12, "Campaña municipal de compostaxe")], total_pages=2)
            self.fail(f"Unexpected archive request: {url}")

        result = read_wordpress_archive(fetch=fake_fetch)
        self.assertEqual(result.board_url, ARCHIVE)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual([row["id"] for row in result.anuncios], ["meira-wp-11", "meira-wp-12"])
        self.assertEqual(result.anuncios[1]["titulo"], "Campaña municipal de compostaxe")
        self.assertEqual(len(calls), 4)


if __name__ == "__main__":
    unittest.main()
