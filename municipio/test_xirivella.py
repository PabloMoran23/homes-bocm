import tempfile
import unittest
import urllib.error
from pathlib import Path

from municipio.adapters.xirivella import (
    PGOU_PAGE,
    XirivellaAyuntamientoAdapter,
    parse_pgou_pdfs,
)

PGOU_HTML = """
<title>PGOU - Ajuntament de Xirivella</title>
<ul>
<li><a href="https://www.xirivella.es/sites/www.xirivella.es/files/users/urbanisme/MPGX_12.pdf">Modificació puntual número 12</a></li>
<li><a href="https://www.xirivella.es/sites/www.xirivella.es/files/Ayuntamiento/actividades/MPGX_15_j30_atica.pdf">Modificació puntual número 15</a></li>
<li><a href="https://www.xirivella.es/sites/www.xirivella.es/files/users/urbanisme/NNUU_BOPV_5_IV_1991.pdf">Normes urbanístiques BOP 05.04.1991</a></li>
<li><a href="https://www.xirivella.es/sites/www.xirivella.es/files/xirivella/Pdf/MANUAL_XIRIVELLA.pdf">Identitat corporativa</a></li>
</ul>
"""


class XirivellaPgouTests(unittest.TestCase):
    def test_pgou_page_keeps_planning_pdfs_and_drops_the_brand_manual(self):
        rows = parse_pgou_pdfs(PGOU_HTML, PGOU_PAGE)
        self.assertEqual(
            [row["titulo"] for row in rows],
            [
                "Modificació puntual número 12",
                "Modificació puntual número 15",
                "Normes urbanístiques BOP 05.04.1991",
            ],
        )
        self.assertEqual(rows[0]["tipo"], "modificación PGOU")
        self.assertEqual(rows[1]["tipo"], "modificación PGOU")
        self.assertEqual(rows[0]["origen"], "pgou_pdf")
        self.assertIsNone(rows[0]["fecha"])
        self.assertNotIn("urbanisme", rows[1]["url"])
        self.assertEqual(rows[2]["tipo"], "normas urbanísticas")
        self.assertEqual(rows[2]["fecha"], "1991-04-05")

    def test_backfill_writes_pgou_rows_when_the_bulletin_is_down(self):
        class FakeAdapter(XirivellaAyuntamientoAdapter):
            def _fetch(self, url, **kwargs):
                if url == PGOU_PAGE:
                    return PGOU_HTML
                raise urllib.error.URLError("bulletin down")

        adapter = FakeAdapter(
            "xirivella",
            {"request_delay_s": 0, "fetch_web_seeds": False, "wfs_as_proyectos": False},
        )
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "proyectos.jsonl"
            stats = adapter.backfill_proyectos(out)
            lines = [line for line in out.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertEqual(stats["rows"], 3)
        self.assertEqual(stats["pgou"], 3)
        self.assertEqual(len(lines), 3)


if __name__ == "__main__":
    unittest.main()
