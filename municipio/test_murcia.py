"""Murcia adapter: keep tablón rows when a secondary source drops the connection."""
from __future__ import annotations

import http.client
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError

from municipio.adapters.murcia import (
    TABLON_URL,
    ULTIMAS_URL,
    WFS_SECTORS_URL,
    MurciaAyuntamientoAdapter,
)
from municipio.manifest import load_manifest


TABLON_HTML = """
<html><body>
<div class="card mb-3">
  <div>
    <div>
      <div>
        <time datetime="2026-12-22T00:00:00Z">22/12/2026</time>
        <p class="fw-bold">
          SOMETIMIENTO A INFORMACIÓN PUBLICA DE LA DOCUMENTACIÓN INTEGRANTE DEL AVANCE DEL PLAN ESPECIAL DE REORDENACIÓN URBANA DEL ÁMBITO UM-064 EN LOS GARRES
        </p>
        <a href="/sites/default/files/archivos-anuncios/tti-um064.pdf" aria-label="Ver texto del anuncio (PDF)">PDF</a>
      </div>
    </div>
  </div>
</div>
<div class="card mb-3">
  <div>
    <div>
      <div>
        <time datetime="2026-12-26T00:00:00Z">26/12/2026</time>
        <p class="fw-bold">
          Aprobación padrón de la Tasa por aprovechamiento especial o utilización privativa de la vía pública con mercadillos semanales
        </p>
        <a href="/sites/default/files/archivos-anuncios/tti-tasas.pdf" aria-label="Ver texto del anuncio (PDF)">PDF</a>
      </div>
    </div>
  </div>
</div>
<a href="?page=0" class="page-link">1</a>
</body></html>
"""

ULTIMAS_HTML = """
<html><body>
<div id="MainContent_myDIV1" class="mitipodiv">
  <b>Figura:</b> ZM-CH4 - P.P. CHURRA
  <b>Expediente:</b> 0123/2026/PL
  <b>Descripción:</b> MODIFICACION PUNTUAL DEL PLAN PARCIAL
  <b>Fecha de publicación:</b> 15/12/2026
  <a href='desarrollo.aspx?sc=1'>Acceso directo a los documentos digitalizados del proyecto</a>
</div>
</body></html>
"""


def _adapter() -> MurciaAyuntamientoAdapter:
    return MurciaAyuntamientoAdapter("murcia", {"request_delay_s": 0, "max_tablon_pages": 0})


class MurciaAdapterTests(unittest.TestCase):
    def test_manifest_points_at_murcia_adapter(self):
        manifest = load_manifest("murcia")
        self.assertEqual(manifest.portal.adapter, "municipio.adapters.murcia:MurciaAyuntamientoAdapter")
        self.assertEqual(manifest.portal.base_url, "https://sede.murcia.es")

    def test_tablon_keeps_planning_notice_and_skips_tax_notice(self):
        adapter = _adapter()
        rows = adapter._parse_tablon_cards(TABLON_HTML)
        self.assertEqual(len(rows), 2)
        adapter._fetch = lambda url: TABLON_HTML  # type: ignore[method-assign]
        adapter._load_sectors = lambda: {}  # type: ignore[method-assign]
        proyectos, licencias = adapter._collect_tablon()
        self.assertEqual(licencias, [])
        self.assertEqual(len(proyectos), 1)
        self.assertIn("PLAN ESPECIAL", proyectos[0]["titulo"])
        self.assertTrue(proyectos[0]["url"].endswith("/sites/default/files/archivos-anuncios/tti-um064.pdf"))

    def test_infourb_timeout_keeps_tablon_projects(self):
        adapter = _adapter()

        def fetch(url: str) -> str:
            if url.startswith(TABLON_URL):
                return TABLON_HTML
            if url == ULTIMAS_URL:
                raise TimeoutError("timed out")
            raise AssertionError(url)

        adapter._fetch = fetch  # type: ignore[method-assign]
        adapter._load_sectors = lambda: {}  # type: ignore[method-assign]
        with tempfile.TemporaryDirectory() as folder:
            stats = adapter.update_proyectos(Path(folder) / "proyectos.jsonl", Path(folder) / "state.json")
            written = (Path(folder) / "proyectos.jsonl").read_text(encoding="utf-8")
        self.assertEqual(stats["status"], "ok")
        self.assertEqual(stats["rows"], 1)
        self.assertIn("UM-064", written)

    def test_infourb_disconnect_keeps_tablon_projects(self):
        adapter = _adapter()

        def fetch(url: str) -> str:
            if url.startswith(TABLON_URL):
                return TABLON_HTML
            if url == ULTIMAS_URL:
                raise http.client.RemoteDisconnected("Remote end closed connection without response")
            raise AssertionError(url)

        adapter._fetch = fetch  # type: ignore[method-assign]
        adapter._load_sectors = lambda: {}  # type: ignore[method-assign]
        rows = adapter._collect_proyectos()
        self.assertEqual(len(rows), 1)
        self.assertIn("PLAN ESPECIAL", rows[0]["titulo"])

    def test_tablon_tls_failure_still_reads_infourb(self):
        adapter = _adapter()

        def fetch(url: str) -> str:
            if url.startswith(TABLON_URL):
                raise URLError("The handshake operation timed out")
            if url == ULTIMAS_URL:
                return ULTIMAS_HTML
            raise AssertionError(url)

        adapter._fetch = fetch  # type: ignore[method-assign]
        adapter._load_sectors = lambda: {}  # type: ignore[method-assign]
        rows = adapter._collect_proyectos()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["expediente"], "0123/2026/PL")
        self.assertEqual(rows[0]["origen"], "infourb_ultimas")

    def test_wfs_timeout_does_not_drop_tablon_projects(self):
        adapter = _adapter()

        def fetch(url: str) -> str:
            if url.startswith(TABLON_URL):
                return TABLON_HTML
            if url == ULTIMAS_URL:
                raise TimeoutError("timed out")
            raise AssertionError(url)

        def fetch_json(url: str) -> dict:
            self.assertEqual(url, WFS_SECTORS_URL)
            raise TimeoutError("timed out")

        adapter._fetch = fetch  # type: ignore[method-assign]
        adapter._fetch_json = fetch_json  # type: ignore[method-assign]
        rows = adapter._collect_proyectos()
        self.assertEqual(len(rows), 1)
        self.assertIsNone(rows[0].get("lat"))
        self.assertNotIn("geom_geojson", rows[0])


if __name__ == "__main__":
    unittest.main()
