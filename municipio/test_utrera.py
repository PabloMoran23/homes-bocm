from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from municipio.adapters.utrera import (
    SITUA_INVENTORY,
    UtreraAyuntamientoAdapter,
    parse_situa_detail,
    parse_situa_page,
)
from municipio.manifest import load_yaml


PROJECTS = [
    {
        "id": 1,
        "date": "2026-02-16T10:00:00",
        "link": "https://www.utrera.org/project/plan-parcial-el-torno/",
        "title": {"rendered": "Plan parcial El Torno"},
        "project_category": [12],
    },
    {
        "id": 2,
        "date": "2025-07-15T10:00:00",
        "link": "https://www.utrera.org/project/servicio-de-licencias-urbanisticas/",
        "title": {"rendered": "Servicio de licencias urbanísticas"},
        "project_category": [685],
    },
    {
        "id": 3,
        "date": "2024-01-10T10:00:00",
        "link": "https://www.utrera.org/project/fiestas/",
        "title": {"rendered": "Programa de fiestas"},
        "project_category": [99],
    },
]


def situa_page(code="7030", total=1, figura="PGOU", fecha="21/12/01"):
    return {
        "iTotalDisplayRecords": total,
        "iTotalRecords": total,
        "aaData": [[
            "SEVILLA",
            "UTRERA",
            figura,
            fecha,
            "Adaptado LOUA",
            "",
            f'<a class="docuPlan" name="{code}" href="#"></a>',
            "",
        ]],
    }


def situa_detail(code="7030", figura="PGOU - Plan General de Ordenación Urbanística"):
    entries = [{
        "nombre": "Normas",
        "enlace": '<a class="descargaDoc" href="descargaDocumentos.jsf?doc=12"></a>',
        "clave": "106083",
    }]
    return f'''<input name="codFigura" value="{code}"><table>
<tr><td><span class="area-filter-label">Figura:</span></td><td>{figura}</td></tr>
<tr><td><span class="area-filter-label">Objeto:</span></td><td>2001, y TR 2002</td></tr>
<tr><td><span class="area-filter-label">Ámbito Territorial:</span></td><td>MUNICIPAL - Municipal UTRERA</td></tr>
<tr><td><span class="area-filter-label">Fecha de Aprobación:</span></td><td>21/12/01</td></tr>
</table><script>var mapa={json.dumps(entries)};</script>'''


class UtreraAdapterTests(unittest.TestCase):
    def _adapter(self) -> UtreraAyuntamientoAdapter:
        return UtreraAyuntamientoAdapter("utrera", {"request_delay_s": 0})

    def test_collect_wp_projects_uses_one_listing(self) -> None:
        adapter = self._adapter()
        urls: list[str] = []

        def fake_fetch_json(url: str):
            urls.append(url)
            query = parse_qs(urlparse(url).query)
            self.assertNotIn("search", query)
            self.assertNotIn("project_category", query)
            self.assertEqual(query.get("_fields"), ["id,date,modified,link,title,project_category"])
            return PROJECTS

        with patch.object(adapter, "_fetch_json", side_effect=fake_fetch_json):
            first = adapter._collect_wp_projects()
            second = adapter._collect_wp_projects()

        self.assertEqual(len(urls), 1)
        self.assertEqual(first, second)
        titles = {row["titulo"] for row in first}
        self.assertIn("Plan parcial El Torno", titles)
        self.assertIn("Servicio de licencias urbanísticas", titles)
        self.assertNotIn("Programa de fiestas", titles)

    def test_wp_timeout_does_not_abort_collection(self) -> None:
        adapter = self._adapter()
        with patch.object(adapter, "_fetch_json", side_effect=TimeoutError("timed out")):
            self.assertEqual(adapter._collect_wp_projects(), [])

    def test_failed_host_is_skipped_on_later_urls(self) -> None:
        adapter = self._adapter()
        calls: list[str] = []

        def boom(req, timeout=20):
            calls.append(req.full_url)
            raise TimeoutError("timed out")

        with patch.object(adapter._opener, "open", side_effect=boom):
            with self.assertRaises(TimeoutError):
                adapter._fetch("https://www.utrera.org/wp-json/wp/v2/project")
            with self.assertRaises(Exception):
                adapter._fetch("https://www.utrera.org/pgou2002/")
        self.assertEqual(calls, ["https://www.utrera.org/wp-json/wp/v2/project"])

    def test_municipal_outage_reads_situa_inventory(self) -> None:
        adapter = self._adapter()
        instruments = parse_situa_page(situa_page())[1]
        situa_rows = [parse_situa_detail(situa_detail(), instruments[0])]
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            adapter, "_collect_board", return_value=[]
        ), patch.object(adapter, "_collect_wp_projects", return_value=[]), patch.object(
            adapter, "_collect_wp_posts", return_value=[]
        ), patch.object(adapter, "_collect_pgou_pdfs", return_value=[]), patch.object(
            adapter, "_collect_situa", return_value=situa_rows
        ):
            out = Path(tmp) / "proyectos.jsonl"
            stats = adapter.backfill_proyectos(out)
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line]

        self.assertEqual(stats["fallback"], "municipal_tls")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["origen"], "situa_planes_aprobados")
        self.assertEqual(rows[0]["codigo_ine"], "41095")
        self.assertEqual(
            rows[0]["documentos"][0]["url"],
            "https://ws132.juntadeandalucia.es/situadifusion/pages/descargaDocumentos.jsf?doc=12",
        )

    def test_situa_parser_rejects_other_municipality(self) -> None:
        payload = situa_page()
        payload["aaData"][0][1] = "SEVILLA"
        with self.assertRaises(ValueError):
            parse_situa_page(payload)
        instrument = parse_situa_page(situa_page())[1][0]
        with self.assertRaises(ValueError):
            parse_situa_detail(situa_detail().replace("Municipal UTRERA", "Municipal OTRA"), instrument)

    def test_manifest_keeps_refresh_enabled(self) -> None:
        raw = load_yaml(Path("data/municipios/utrera/manifest.yaml"))
        self.assertNotEqual(raw.get("schedule", {}).get("enabled"), False)
        self.assertEqual(raw["portal"]["adapter"], "municipio.adapters.utrera:UtreraAyuntamientoAdapter")


if __name__ == "__main__":
    unittest.main()
