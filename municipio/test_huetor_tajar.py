"""Huétor Tájar: el tablón urbanístico se guarda aunque el dossier no responda."""

import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.huetor_tajar import HuetorTajarAyuntamientoAdapter


def _row(title: str, expediente: str, procedimiento: str, categoria: str, fecha: str, doc_id: str) -> str:
    return (
        "<tr>"
        f'<td class="class_name"><a title="{title}" href="/preview-document/{doc_id}">{title}</a></td>'
        f'<td class="class_folderCode">{expediente}</td>'
        f'<td class="class_folderName">{procedimiento}</td>'
        f'<td class="class_boardCategory">{categoria}</td>'
        f'<td class="class_description">{title}</td>'
        f'<td class="class_dateFrom">{fecha}</td>'
        "</tr>"
    )


BOARD = "\n".join(
    [
        "<table>",
        _row(
            "Anuncio de aprobación inicial ordenanza reguladora de las condiciones de edificacion y los criterios de aplicación de las normas subsidiarias de planeamiento.",
            "1933/2026",
            "Disposiciones Normativas",
            "Ordenanzas y reglamentos",
            "18/12/2026",
            "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
        ),
        _row(
            "Informacion publica licencia ambiental Heladeria-Yogurteria en Plaza de los Bermejales, nº 5",
            "792/2021",
            "Licencias de Actividad",
            "Anuncios",
            "03/12/2026",
            "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
        ),
        _row(
            "Acta de 10 de diciembre de 2026 proceso de selección 4 plazas de policia local",
            "1968/2025",
            "Selecciones de Personal y Provisiones de Puestos",
            "Empleo Público",
            "14/12/2026",
            "cccccccc-cccc-4ccc-8ccc-cccccccccccc",
        ),
        "</table>",
    ]
)

WEB = """
<a href="https://huetortajar.org/wp-content/uploads/2020/01/MEMORIA-ADAPTACION-PARCIAL.pdf">Memoria Adaptación Parcial NNSS</a>
<a href="https://mcayouthrun.com/App_Privacy_Policy.pdf">App Privacy</a>
"""


class HuetorTajarTests(unittest.TestCase):
    def _adapter(self) -> HuetorTajarAyuntamientoAdapter:
        return HuetorTajarAyuntamientoAdapter("huetor-tajar", config={"request_delay_s": 0, "sede_attempts": 2})

    def test_board_keeps_planning_and_activity_licence(self):
        adapter = self._adapter()
        with patch.object(adapter, "_fetch", return_value=BOARD):
            proyectos = adapter._collect_board()
            licencias = [adapter._board_to_licencia(row) for row in proyectos]
            planes = [adapter._board_to_proyecto(row) for row in proyectos]
        licencias = [row for row in licencias if row]
        planes = [row for row in planes if row]
        self.assertEqual(len(licencias), 1)
        self.assertEqual(licencias[0]["fecha_concesion"], "2026-12-03")
        self.assertIn("Heladeria", licencias[0]["titulo"])
        titulos = " ".join(row["titulo"] for row in planes + licencias).lower()
        self.assertIn("normas subsidiarias", titulos)
        self.assertIn("heladeria", titulos)
        self.assertNotIn("policia", titulos)

    def test_dossier_timeout_still_writes_the_board(self):
        adapter = self._adapter()

        def fetch(url: str) -> str:
            if url.rstrip("/").endswith("/dossier"):
                raise urllib.error.URLError("timed out")
            return BOARD

        with tempfile.TemporaryDirectory() as tmp, patch.object(adapter, "_fetch", side_effect=fetch):
            out = Path(tmp) / "licencias.jsonl"
            result = adapter.update_licencias(out, Path(tmp) / "state.json")
            self.assertEqual(result["status"], "ok")
            self.assertGreaterEqual(result["rows"], 4)
            text = out.read_text(encoding="utf-8")
        self.assertIn("Heladeria", text)
        self.assertNotIn("policia local", text.lower())

    def test_sede_gives_up_after_two_attempts(self):
        adapter = self._adapter()
        calls = {"n": 0}

        def boom(*_args, **_kwargs):
            calls["n"] += 1
            raise TimeoutError("The read operation timed out")

        with patch.object(adapter._opener, "open", side_effect=boom):
            with self.assertRaises(urllib.error.URLError):
                adapter._request_with_retry("https://huetortajar.sedelectronica.es/dossier")
        self.assertEqual(calls["n"], 2)

    def test_web_keeps_local_nnss_and_drops_foreign_pdfs(self):
        adapter = self._adapter()
        with patch.object(adapter, "_fetch", return_value=WEB):
            rows = adapter._collect_web_pdfs()
        urls = [row["url"] for row in rows]
        self.assertEqual(urls, ["https://huetortajar.org/wp-content/uploads/2020/01/MEMORIA-ADAPTACION-PARCIAL.pdf"])


if __name__ == "__main__":
    unittest.main()
