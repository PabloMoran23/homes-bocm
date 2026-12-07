import unittest
from unittest.mock import patch

from municipio.gestiona_board import BoardResult
from municipio.adapters.setenil_de_las_bodegas import (
    LEGACY, SetenilDeLasBodegasAdapter, parse_legacy_page,
)


def card(doc_id, title):
    return f'''<div class="pd-filenamebox-bt"><div class="pd-filename"><a href="?download={doc_id}:{title.lower().replace(' ', '-')}">{title}</a></div></div>'''


class Response:
    def __init__(self, text):
        self.text = text

    def raise_for_status(self):
        return None


class SetenilNoticesTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_absolute_attachment(self):
        rows = parse_legacy_page(card(100, "Horario de autobuses"))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Horario de autobuses")
        self.assertEqual(rows[0]["fuente"], "web_municipal_phoca")
        self.assertTrue(rows[0]["url"].startswith("https://www.setenildelasbodegas.es/"))
        self.assertIsNone(rows[0].get("fecha_documentada"))

    def test_reader_visits_all_discovered_category_pages_and_pagination(self):
        first = (
            '<a href="/ayuntamiento/tablon-de-anuncios/10-edictos">Edictos</a>'
            + card(101, "Bando de fiestas")
            + '<a href="?start=20">2</a>'
        )
        second = card(102, "Horario de autobuses")
        category = card(102, "Horario de autobuses")
        adapter = SetenilDeLasBodegasAdapter("setenil-de-las-bodegas")

        def fake_get(url, **kwargs):
            if url == LEGACY:
                return Response(first)
            if "10-edictos" in url:
                return Response(category)
            if "start=20" in url:
                return Response(second)
            self.fail(f"unexpected URL {url}")

        with patch("municipio.adapters.setenil_de_las_bodegas.read_board", return_value=BoardResult(
            board_url="https://setenil.example/board/", anuncios=[], clicks=0, truncated=False
        )), patch.object(adapter, "_get", side_effect=fake_get):
            result = adapter.read_anuncios("https://setenil.example/board/")

        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Bando de fiestas", "Horario de autobuses"})
        self.assertEqual(len(result.anuncios), 2)
        self.assertGreaterEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
