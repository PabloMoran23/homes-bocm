from __future__ import annotations

import tempfile
import unittest
import json
import struct
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from municipio.adapters.bunuel import BunuelAyuntamientoAdapter, parse_dbf, parse_list_page


def _page(records: list[tuple[str, str, str]], selected: int = 0, pages: int = 1) -> str:
    rows = "".join(
        f'<tr><td><a href="anuncio.aspx?id={notice_id}"><img alt="{title}" /></a></td>'
        f'<td>{date_range}</td><td>{title}</td></tr>'
        for notice_id, date_range, title in records
    )
    options = "".join(
        f'<option value="{number}"{" selected=\"selected\"" if number == selected else ""}>'
        f'Página {number + 1} de {pages}</option>'
        for number in range(pages)
    )
    return (
        '<form id="aspnetForm"><input name="__VIEWSTATE" value="test" />'
        '<select name="ctl00$ctl00$cphM$cph$ddlArea"><option selected="selected" value="">Todas</option></select>'
        '<select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">' + options + '</select></form>'
        '<table class="gridview"><tr><th></th><th>Fecha</th><th>Anuncio</th></tr>' + rows + '</table>'
    )


class _Response:
    def __init__(self, text: str):
        self.text = text

    def raise_for_status(self):
        return None


class _Session:
    def __init__(self):
        self.headers = {}
        self.posts: list[dict[str, str]] = []

    def get(self, url, timeout):
        if "anuncio.aspx?id=" in url:
            notice_id = url.split("id=")[-1]
            return _Response(
                '<div class="contenido-conmenu-derecha">Expuesto actualmente desde el día '
                '02/03/2026 <div class="adjunto"><div class="adjunto-titulo">Bases</div>'
                f'<a href="documento.aspx?id={notice_id}99&amp;modo=guardar">PDF</a></div>'
                f'<p>Código de anuncio: {notice_id}</p></div>'
            )
        archive = "pub=false" in url
        return _Response(_page([("10", "01/03/2026 - 20/03/2026", "BANDO DE FIESTAS")], pages=2) if not archive else
                         _page([("30", "01/01/2025 - 15/01/2025", "APROBACIÓN DEFINITIVA DE ORDENANZA")], pages=1))

    def post(self, url, data, headers, timeout):
        self.posts.append(data)
        return _Response(_page([("20", "04/03/2026 - 22/03/2026", "CONVOCATORIA DE EMPLEO")], selected=1, pages=2))


def _dbf_fixture() -> bytes:
    fields = [("FEATURE", "N", 7), ("MUNICIPIO", "C", 20), ("INSTRUMENT", "C", 30),
              ("URLSIUN", "C", 100), ("URLBON", "C", 100)]
    header_len = 32 + 32 * len(fields) + 1
    record_len = 1 + sum(width for _, _, width in fields)
    header = bytearray(32)
    header[0] = 3
    header[4:8] = struct.pack("<I", 1)
    header[8:10] = struct.pack("<H", header_len)
    header[10:12] = struct.pack("<H", record_len)
    descriptors = bytearray()
    for name, kind, width in fields:
        descriptor = bytearray(32)
        descriptor[:len(name)] = name.encode("ascii")
        descriptor[11] = ord(kind)
        descriptor[16] = width
        descriptors.extend(descriptor)
    values = ["3600002", "Buñuel", "Plan Municipal",
              "https://administracionelectronica.navarra.es/SIUN_Consulta/Index.html#/instrumento/16199",
              "http://www.navarra.es/home_es/Actualidad/BON/Boletines/2011/47/Anuncio-7/"]
    row = bytearray(b" ")
    for (_, _, width), value in zip(fields, values):
        row.extend(value.encode("cp1252").ljust(width, b" "))
    return bytes(header + descriptors + b"\x0d" + row + b"\x1a")


class _ZipResponse:
    def __init__(self, content):
        self.content = content

    def raise_for_status(self):
        return None


class BunuelAdapterTests(unittest.TestCase):
    def test_parse_notice_list_preserves_non_urban_notice_and_dates(self):
        page = _page([("71", "05/04/2026 - 19/04/2026", "BANDO DE FIESTAS PATRONALES")])
        rows = parse_list_page(page, "https://sedeelectronica.bunuel.es/tablondeanuncios/default.aspx")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "bunuel-sedipualba-71")
        self.assertEqual(rows[0]["titulo"], "BANDO DE FIESTAS PATRONALES")
        self.assertEqual(rows[0]["fecha_exposicion_desde"], "2026-04-05")
        self.assertEqual(rows[0]["fecha_exposicion_hasta"], "2026-04-19")

    def test_read_anuncios_visits_pagination_and_archive_without_filters(self):
        fake_session = _Session()
        with tempfile.TemporaryDirectory() as tmp, \
             patch("municipio.adapters.bunuel.requests.Session", return_value=fake_session), \
             patch("municipio.adapters.bunuel.time.sleep"):
            adapter = BunuelAyuntamientoAdapter("bunuel", {"evidence_dir": tmp, "request_delay_s": 0})
            result = adapter.read_anuncios("https://sedeelectronica.bunuel.es/tablondeanuncios/default.aspx")
            self.assertEqual({row["id"] for row in result.anuncios}, {
                "bunuel-sedipualba-10", "bunuel-sedipualba-20", "bunuel-sedipualba-30",
            })
            # The active list's second page is an employment notice; all categories are retained.
            self.assertEqual(next(row for row in result.anuncios if row["id"].endswith("20"))["titulo"], "CONVOCATORIA DE EMPLEO")
            self.assertEqual(result.clicks, 3)  # two active pages plus the archive page
            self.assertFalse(result.truncated)
            self.assertEqual(fake_session.posts[0]["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"], "1")
            self.assertTrue(any(row.get("estado_tablero") == "retirado" for row in result.anuncios))
            self.assertTrue(all(row.get("adjuntos") for row in result.anuncios))
            self.assertTrue((Path(tmp) / "active_page_002.html").exists())
            self.assertTrue((Path(tmp) / "capture_summary.json").exists())

    def test_planning_inventory_emits_verified_plan_without_inferred_dates_or_coordinates(self):
        archive_bytes = BytesIO()
        with ZipFile(archive_bytes, "w") as archive:
            archive.writestr("planning.dbf", _dbf_fixture())
        self.assertEqual(parse_dbf(_dbf_fixture())[0]["MUNICIPIO"], "Buñuel")
        with tempfile.TemporaryDirectory() as tmp, patch(
            "municipio.adapters.bunuel.requests.get", return_value=_ZipResponse(archive_bytes.getvalue())
        ):
            output = Path(tmp) / "proyectos.jsonl"
            adapter = BunuelAyuntamientoAdapter("bunuel")
            report = adapter.backfill_proyectos(output)
            row = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(report["rows"], 1)
            self.assertEqual(row["id"], "bunuel-plan-idena-3600002")
            self.assertIsNone(row["fecha_publicacion"])
            self.assertIsNone(row["lat"])
            self.assertIsNone(row["lon"])
            self.assertTrue(row["url"].startswith("https://"))


if __name__ == "__main__":
    unittest.main()
