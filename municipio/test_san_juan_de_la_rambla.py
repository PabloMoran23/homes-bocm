import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

from municipio.adapters.san_juan_de_la_rambla import SanJuanDeLaRamblaAyuntamientoAdapter

WP = "https://www.sanjuandelarambla.es"
SEDE = "https://sede.sanjuandelarambla.es"
INDEX = f"{WP}/sitemap_index.xml"
POSTS = f"{WP}/post-sitemap.xml"
PAGES = f"{WP}/page-sitemap.xml"
PMUS = f"{WP}/actualidad/ayuntamiento/actualizacion-del-pmus/"
SITCAN = (
    "https://opendata.sitcan.es/api/3/action/package_show"
    "?id=planeamiento-urbanistico-de-san-juan-de-la-rambla"
)
SPA = (
    "<!DOCTYPE html><html><head><title>Sede Electrónica</title>"
    '<meta name="description" content="Sede electrónica del grupo ATM-Maggioli">'
    '<base href="/"></head><body></body></html>'
)
INDEX_XML = f"""<?xml version="1.0" encoding="UTF-8"?>
<sitemapindex>
  <sitemap><loc>{POSTS}</loc></sitemap>
  <sitemap><loc>{PAGES}</loc></sitemap>
  <sitemap><loc>{WP}/category-sitemap.xml</loc></sitemap>
</sitemapindex>
"""
POST_XML = f"<urlset><url><loc>{PMUS}</loc></url><url><loc>{WP}/actualidad/fiestas/</loc></url></urlset>"
PAGE_XML = f"<urlset><url><loc>{WP}/areas-municipales/area-de-urbanismo/</loc></url></urlset>"
PMUS_HTML = "<title>Actualización del PMUS de San Juan de la Rambla</title><p>plan de movilidad</p>"
SITCAN_JSON = json.dumps(
    {
        "success": True,
        "result": {
            "resources": [
                {
                    "name": "Aprobación Definitiva de Plan Parcial Los Toscales P.P.13 de San Juan de La Rambla",
                    "url": "https://geobdp.grafcan.es/core/documentos/1021/",
                }
            ]
        },
    }
)


class SanJuanDeLaRamblaSitemapTests(unittest.TestCase):
    def _adapter(self) -> SanJuanDeLaRamblaAyuntamientoAdapter:
        return SanJuanDeLaRamblaAyuntamientoAdapter(
            "san-juan-de-la-rambla",
            {
                "request_delay_s": 0,
                "seed_pages": [f"{SEDE}/publico/territorio/informeurbanistico"],
            },
        )

    def test_read_timeout_is_a_urlerror_so_one_hung_url_does_not_abort_the_step(self):
        adapter = self._adapter()
        with mock.patch(
            "municipio.adapters.san_juan_de_la_rambla.urllib.request.urlopen",
            side_effect=TimeoutError("The read operation timed out"),
        ):
            with self.assertRaises(urllib.error.URLError):
                adapter._fetch(f"{WP}/post-sitemap1.xml")

    def test_discovery_follows_the_yoast_index_and_skips_numbered_sitemaps(self):
        adapter = self._adapter()
        fetched: list[str] = []

        def fake_fetch(url: str) -> str:
            fetched.append(url)
            if url == INDEX:
                return INDEX_XML
            if url == POSTS:
                return POST_XML
            if url == PAGES:
                return PAGE_XML
            if "post-sitemap1" in url:
                raise AssertionError(url)
            raise urllib.error.URLError("unused")

        adapter._fetch = fake_fetch  # type: ignore[method-assign]
        self.assertEqual(adapter._discover_wp_posts(), [PMUS])
        self.assertNotIn(f"{WP}/category-sitemap.xml", fetched)
        self.assertNotIn(f"{WP}/post-sitemap1.xml", fetched)

    def test_backfill_keeps_sitcan_when_the_sede_is_an_spa_shell(self):
        adapter = self._adapter()

        def fake_fetch(url: str) -> str:
            if "post-sitemap1" in url:
                raise AssertionError(url)
            if url == INDEX:
                return INDEX_XML
            if url == POSTS:
                return POST_XML
            if url == PAGES:
                return PAGE_XML
            if url == PMUS:
                return PMUS_HTML
            if url == SITCAN:
                return SITCAN_JSON
            if url.startswith(SEDE) or "geobdp.grafcan.es" in url:
                return SPA
            raise urllib.error.URLError(url)

        adapter._fetch = fake_fetch  # type: ignore[method-assign]
        with tempfile.TemporaryDirectory() as tmp:
            proyectos = Path(tmp) / "proyectos.jsonl"
            licencias = Path(tmp) / "licencias.jsonl"
            proy_stats = adapter.backfill_proyectos(proyectos)
            lic_stats = adapter.backfill_licencias(licencias)
            proy_lines = [line for line in proyectos.read_text(encoding="utf-8").splitlines() if line.strip()]
            lic_lines = [line for line in licencias.read_text(encoding="utf-8").splitlines() if line.strip()]
        titles = [json.loads(line)["titulo"] for line in proy_lines]
        self.assertEqual(
            titles,
            ["Aprobación Definitiva de Plan Parcial Los Toscales P.P.13 de San Juan de La Rambla"],
        )
        self.assertEqual(proy_stats["rows"], 1)
        self.assertEqual(lic_lines, [])
        self.assertEqual(lic_stats["status"], "ok")


if __name__ == "__main__":
    unittest.main()
