import unittest
from urllib.parse import parse_qs, urlparse
from unittest.mock import patch

from municipio.adapters.brozas import (
    BrozasAyuntamientoAdapter,
    enrich_archive_record,
    parse_bandomovil_page,
    parse_archive_page,
)
from municipio.gestiona_board import BoardResult


def archive_html(items):
    cards = "".join(
        f'<div class="card"><a class="card-title" href="/tablon-de-anuncios/-/asset_publisher/x/content/id/{n}">{title}</a></div>'
        for n, title in items
    )
    return "<html><body>" + cards + "</body></html>"


class BrozasAdapterTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_explicit_fields(self):
        rows = parse_archive_page(archive_html([(101, "Proceso selectivo de peón municipal")]))
        self.assertEqual(len(rows), 1)
        self.assertIn("Proceso selectivo", rows[0]["titulo"])
        self.assertEqual(rows[0]["expediente"], None)
        row = enrich_archive_record(rows[0], "<main>Publicado el 9 septiembre 2025</main>")
        self.assertEqual(row["fecha_publicacion"], "2025-09-09")
        self.assertIsNone(enrich_archive_record(rows[0], "<main>Sin fecha publicada</main>")["fecha_publicacion"])

    def test_reader_visits_multiple_archive_pages_and_returns_union(self):
        adapter = BrozasAyuntamientoAdapter("brozas", {})
        page1 = archive_html([(1, "Proceso selectivo de peón municipal"), (2, "Anuncio de información pública")])
        page2 = archive_html([(3, "Modificación puntual del planeamiento")])

        def fake_fetch(url):
            if "/content/id/" in url:
                return "<main>Publicado el 4 marzo 2024</main>"
            current = int(parse_qs(urlparse(url).query).get(
                "_com_liferay_asset_publisher_web_portlet_AssetPublisherPortlet_INSTANCE_mhQHI2oc3CU1_cur", ["1"]
            )[0])
            return {1: page1, 2: page2}.get(current, "<html><body>No results</body></html>")

        def fake_gest_reader(url):
            return BoardResult(board_url=url, anuncios=[], clicks=0, truncated=False)

        with patch("municipio.adapters.brozas.PAGE_SIZE", 2):
            result = adapter.read_anuncios(
                "https://brozas.sedelectronica.es/board/",
                fetch=fake_fetch,
                gestion_reader=fake_gest_reader,
                sleep=lambda _: None,
            )
        self.assertEqual(len(result.anuncios), 3)
        self.assertTrue(any("Proceso selectivo" in row["titulo"] for row in result.anuncios))
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 6)  # two archive pages, three details, one Bando Móvil list

    def test_bandomovil_keeps_general_communication_and_original_category(self):
        html = '''<ul class="post-list"><li><a href="/brozas/12345/0"><div class="post">
          <div class="post-category"><h3>Aviso general</h3></div>
          <div class="post-publication">04-Diciembre-2026 18:53</div>
          <span class="badge">Información General</span>
          <div class="comunicadobody">Corte de agua anunciado.</div>
        </div></a></li></ul>'''
        rows = parse_bandomovil_page(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "brozas-bandomovil-12345")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(rows[0]["categoria"], "Información General")


if __name__ == "__main__":
    unittest.main()
