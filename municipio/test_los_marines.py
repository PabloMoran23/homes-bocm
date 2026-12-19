import tempfile
import unittest
from pathlib import Path

from municipio.adapters.los_marines import LosMarinesAyuntamientoAdapter

PGOU_HTML = """
<html><body>
<a href="/export/sites/losmarines/es/.galleries/Publicaciones-Oficiales/PGOU/01-Memoria-Introduccion.pdf">Memoria</a>
<a href="/export/sites/losmarines/es/.galleries/Publicaciones-Oficiales/PGOU/Normas-Urbanisticas.pdf">Normas</a>
</body></html>
"""


class LosMarinesTablonTimeoutTests(unittest.TestCase):
    def test_tablon_read_timeout_keeps_pgou_pdfs(self):
        adapter = LosMarinesAyuntamientoAdapter("los-marines", {"request_delay_s": 0})

        def fetch(url: str) -> str:
            if "Gtablon" in url:
                raise TimeoutError("The read operation timed out")
            return PGOU_HTML

        adapter._fetch = fetch
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "proyectos.jsonl"
            state = Path(tmp) / "state.json"
            result = adapter.update_proyectos(out, state)
            rows = adapter._load_jsonl(out)

        self.assertEqual(result["status"], "ok")
        pdfs = [row for row in rows if row["url"].endswith(".pdf")]
        self.assertEqual(len(pdfs), 2)
        self.assertTrue(all(row["origen"] == "web_pgou" for row in pdfs))
        self.assertTrue(all("Gtablon" not in row["url"] for row in rows))
