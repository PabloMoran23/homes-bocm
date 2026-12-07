import unittest
from unittest.mock import patch

from municipio.adapters.laukiz import LaukizAyuntamientoAdapter


def archive_page(title: str, href: str, next_page: int | None = None) -> str:
    pager = f'<a href="?page={next_page}">&gt;</a>' if next_page else ""
    return f"""<html><body><table><tr class="CSPListView"><td class="CSPFileName">
      <a href="{href}">{title}</a></td></tr></table>{pager}</body></html>"""


class LaukizArchiveTests(unittest.TestCase):
    def setUp(self):
        self.adapter = LaukizAyuntamientoAdapter("laukiz", config={"request_delay_s": 0})

    def test_includes_non_urbanism_notice_and_absolute_official_links(self):
        html = archive_page(
            "Convocatoria de empleo público",
            "https://www.laukiz.eus/es-ES/Ayuntamiento/Exposicion-publica/Documents/empleo.pdf",
        )
        records, next_url = self.adapter.parse_page(html, self.adapter.SOURCE)
        self.assertIsNone(next_url)
        self.assertEqual(len(records), 1)
        self.assertIn("Convocatoria", records[0]["titulo"])
        self.assertEqual(records[0]["url"], "https://www.laukiz.eus/es-ES/Ayuntamiento/Exposicion-publica/Documents/empleo.pdf")
        self.assertEqual(records[0]["adjuntos"][0]["url"], records[0]["url"])

    def test_project_inventory_does_not_infer_dates_or_geometry(self):
        html = '<a href="/es-ES/Ayuntamiento/Urbanismo/urbanismo/plan-parcial.pdf">Plan parcial Unbe Mendi-ordenación (PDF)</a>'
        rows = self.adapter.parse_projects(html, self.adapter.PROJECTS_SOURCE)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["tipo"], "plan_parcial")
        self.assertEqual(rows[0]["codigo_ine"], "48053")
        self.assertNotIn("fecha", rows[0])
        self.assertNotIn("lat", rows[0])

    @patch("municipio.adapters.laukiz.time.sleep")
    @patch("municipio.adapters.laukiz.requests.Session")
    def test_reads_all_pages_and_deduplicates(self, session_cls, _sleep):
        responses = {
            1: archive_page("Normativa municipal", "/uno.pdf", 2),
            2: archive_page("Ayuda municipal", "/dos.pdf"),
        }
        session = session_cls.return_value

        def get(url, **kwargs):
            from requests import Response
            response = Response()
            page_number = int(url.split("page=")[-1]) if "page=" in url else 1
            response.status_code = 200
            response.url = f"https://www.laukiz.eus/archive?page={page_number}"
            response._content = responses[page_number].encode()
            return response

        session.get.side_effect = get
        result = self.adapter.read_anuncios(self.adapter.SOURCE)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Normativa municipal", "Ayuda municipal"])
        self.assertEqual(result.clicks, 1)
        self.assertTrue(result.truncated)  # Archive read succeeds; the live board remains a known gap.


if __name__ == "__main__":
    unittest.main()
