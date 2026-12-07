from __future__ import annotations

import unittest
from unittest.mock import Mock, patch

from municipio.adapters.campezo import (
    BOARD_URL,
    GENERAL_BOARD_URL,
    CampezoAyuntamientoAdapter,
    parse_board_page,
    parse_pgou_phase,
)


class CampezoBoardTests(unittest.TestCase):
    def test_reads_nested_archive_panels_and_non_urbanism_notice(self):
        html = """
        <div class="tabcontainer">
          <div class="tab">2025</div><section class="tab_content"><ul>
            <li><a href="/uploads/empleo.pdf">Bases bolsa de empleo municipal</a>
                <a href="/uploads/anuncio-botha.pdf">Anuncio BOTHA</a></li>
          </ul></section>
          <div class="tab">2024</div><section class="tab_content"><ul>
            <li><a href="/uploads/plan.pdf">Aprobación inicial del plan</a></li>
          </ul></section>
        </div>
        """
        rows = parse_board_page(html, BOARD_URL, "municipal")
        self.assertEqual(len(rows), 2)
        employment = next(row for row in rows if "empleo" in row["titulo"].lower())
        self.assertEqual(employment["url"], "https://www.kanpezu.eus/uploads/empleo.pdf")
        self.assertEqual(employment["archivo_anio"], "2025")
        self.assertEqual(len(employment["adjuntos"]), 2)
        self.assertIsNone(employment["fecha_publicacion"])
        self.assertIsNone(employment["categoria"])

    def test_read_anuncios_visits_both_archive_pages_and_deduplicates(self):
        municipal = """<div class="tabcontainer"><div class="tab">2025</div>
          <div class="tab_content"><ul><li><a href="/uploads/shared.pdf">Aviso municipal</a></li>
          <li><a href="/uploads/job.pdf">Lista bolsa de empleo</a></li></ul></div></div>"""
        general = """<div class="tabcontainer"><div class="tab">2019</div>
          <div class="tab_content"><ul><li><a href="/uploads/shared.pdf">Aviso municipal</a></li>
          <li>Fecha: 06/05/2019 Expira: 06/06/2019 <a href="/uploads/other.pdf">Anuncio externo</a></li></ul></div></div>"""
        first = Mock(status_code=200, text=municipal, headers={"Content-Type": "text/html"})
        second = Mock(status_code=200, text=general, headers={"Content-Type": "text/html"})
        adapter = CampezoAyuntamientoAdapter("campezo")
        with patch.object(adapter.session, "get", side_effect=[first, second]) as get:
            result = adapter.read_anuncios(BOARD_URL)
        self.assertEqual(get.call_count, 2)
        self.assertEqual([call.args[0] for call in get.call_args_list], [BOARD_URL, GENERAL_BOARD_URL])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 3)
        shared = next(row for row in result.anuncios if row["titulo"] == "Aviso municipal")
        self.assertEqual(shared["fuentes"], [BOARD_URL, GENERAL_BOARD_URL])
        dated = next(row for row in result.anuncios if row["titulo"] == "Anuncio externo")
        self.assertEqual(dated["fecha_publicacion"], "2019-05-06")
        self.assertEqual(dated["fecha_fin"], "2019-06-06")

    def test_parses_paragraph_archive_and_explicit_dates(self):
        html = """<div class="tabcontainer"><div class="tab">2019</div>
        <div class="tab_content"><div class="tab_inner_content">
          <p><a href="/doc.pdf">Convocatoria de empleo público</a></p>
          <p><em>Fecha: 06/05/2019 Expira: 06/06/2019</em></p>
        </div></div></div>"""
        rows = parse_board_page(html, GENERAL_BOARD_URL, "administracion_general")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2019-05-06")
        self.assertEqual(rows[0]["fecha_fin"], "2019-06-06")
        self.assertEqual(rows[0]["url"], "https://www.kanpezu.eus/doc.pdf")

    def test_pgou_phase_requires_and_keeps_public_documents(self):
        html = """<h2>FASE 4: Aprobación inicial (finalizada)</h2>
        <a href="https://drive.google.com/file/d/example/view?usp=sharing">Memorias</a>"""
        project = parse_pgou_phase(html)
        self.assertEqual(project["codigo_ine"], "01017")
        self.assertIsNone(project["fecha_publicacion"])
        self.assertEqual(project["documentos"][0]["url"], "https://drive.google.com/file/d/example/view?usp=sharing")
        with self.assertRaises(ValueError):
            parse_pgou_phase("<h2>otra página</h2>")


if __name__ == "__main__":
    unittest.main()
