import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.mugardos import (
    MUNICIPAL_CATEGORIES,
    MUNICIPAL_POSTS,
    MugardosAyuntamientoAdapter,
    parse_plan_row,
)


class MugardosAdapterTests(unittest.TestCase):
    def test_reads_all_archive_pages_and_keeps_non_urbanism_notice(self):
        adapter = MugardosAyuntamientoAdapter("mugardos")
        calls = []

        def fake_json(url):
            calls.append(url)
            if url.startswith(MUNICIPAL_CATEGORIES):
                return ([{"id": 3, "name": "NOVAS"}, {"id": 23, "name": "PERSOAL, FACENDA E PARTICIPACIÓN"}], {})
            if "&page=1&" in url:
                return ([{
                    "id": 101,
                    "date": "2026-12-04T11:00:00",
                    "link": "https://mugardos.gal/aviso-de-corte-de-auga/",
                    "title": {"rendered": "AVISO DE CORTE DE AUGA"},
                    "excerpt": {"rendered": "Traballos na rede municipal."},
                    "content": {"rendered": '<p>Peche temporal.</p><a href="/wp-content/uploads/aviso.pdf">Descargar aviso</a>'},
                    "categories": [3],
                }], {"X-WP-TotalPages": "2"})
            if "&page=2&" in url:
                return ([{
                    "id": 102,
                    "date": "2026-12-03T09:00:00",
                    "link": "https://mugardos.gal/bolsa-auxiliar/",
                    "title": {"rendered": "BOLSA DE EMPREGO DE AUXILIAR"},
                    "excerpt": {"rendered": ""}, "content": {"rendered": ""}, "categories": [23],
                }], {"X-WP-TotalPages": "2"})
            self.fail(f"Unexpected source URL: {url}")

        with patch.object(adapter, "_json", side_effect=fake_json):
            result = adapter.read_anuncios("https://mugardos.sedelectronica.gal/info.0")
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertTrue(result.truncated)  # main official board remains inaccessible
        first = result.anuncios[0]
        self.assertEqual(first["titulo"], "AVISO DE CORTE DE AUGA")
        self.assertEqual(first["fecha_publicacion"], "2026-12-04")
        self.assertEqual(first["categoria"], "NOVAS")
        self.assertEqual(first["adjuntos"][0]["url"], "https://mugardos.gal/wp-content/uploads/aviso.pdf")
        self.assertTrue(any(url.startswith(MUNICIPAL_POSTS) and "page=2" in url for url in calls))

    def test_siotu_ga_row_extracts_only_explicit_date(self):
        source = """<table><tr><td>15051</td><td>Mugardos</td>
        <td>Plan general de ordenación municipal</td><td>1999-10-19</td>
        <td>Planeamiento general no adaptado a la LOUG</td></tr></table>"""
        row = parse_plan_row(source)
        self.assertEqual(row["codigo_ine"], "15051")
        self.assertEqual(row["fecha_aprob"], "1999-10-19")
        self.assertIsNone(row["geometry"])

    def test_archive_record_identity_is_stable(self):
        from municipio.adapters.mugardos import _post_record

        post = {"id": 55, "date": "", "link": "https://mugardos.gal/aviso/",
                "title": {"rendered": "Aviso"}, "categories": [],
                "content": {"rendered": ""}, "excerpt": {"rendered": ""}}
        self.assertEqual(_post_record(post, {})["id"], _post_record(post, {})["id"])
        self.assertIsNone(_post_record(post, {})["fecha_publicacion"])


if __name__ == "__main__":
    unittest.main()
