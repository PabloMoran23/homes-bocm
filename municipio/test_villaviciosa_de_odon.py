"""Offline parser tests for Villaviciosa de Odón procedure PDFs."""
import unittest

from municipio.adapters.villaviciosa_de_odon import (
    URBANISMO_URL,
    parse_procedure_pdfs,
)
from municipio.manifest import load_manifest


PAGE = "https://www.aytovillaviciosadeodon.es/es/areas-y-servicios/servicios-tecnicos/urbanismo"

FIXTURE = """
<p><a href="/sites/default/files/2026-10/400_LICENCIA_PROYECTO_BASICO.pdf">Licencia de obras proyecto-básico</a></p>
<p><a href="/sites/default/files/2026-10/300_DR_OBRAS.pdf">Declaración responsable de obras</a></p>
<p><a href="/sites/default/files/2026-10/101_SOLICITUD_CEDULA_URBANISTICA.pdf">Cédula urbanística</a></p>
<p><a href="/sites/default/files/2026-10/400_LICENCIA_PROYECTO_BASICO.pdf">Licencia de obras proyecto-básico</a></p>
<p><a href="/sites/default/files/2026-10/200_ESTUDIO_VIABILIDAD.pdf">Estudio de viabilidad</a></p>
"""


class VillaviciosaDeOdonTests(unittest.TestCase):
    def test_procedure_pdfs_keep_only_licence_forms(self):
        rows = parse_procedure_pdfs(FIXTURE, PAGE)
        titles = [row["titulo"] for row in rows]
        self.assertEqual(
            titles,
            ["Licencia de obras proyecto-básico", "Declaración responsable de obras"],
        )
        for row in rows:
            self.assertIsNone(row["fecha_concesion"])
            self.assertIsNone(row["lat"])
            self.assertIsNone(row["lon"])
            self.assertEqual(row["url"], PAGE)
            self.assertTrue(row["pdf_url"].startswith("https://www.aytovillaviciosadeodon.es/sites/default/files/"))
            self.assertIn("no es una concesión", row["nota"])

    def test_manifest_points_at_the_live_catalogue(self):
        manifest = load_manifest("villaviciosa-de-odon")
        self.assertEqual(
            manifest.portal.adapter,
            "municipio.adapters.villaviciosa_de_odon:VillaviciosaDeOdonAyuntamientoAdapter",
        )
        self.assertTrue(manifest.licencias.enabled)
        self.assertEqual(
            URBANISMO_URL,
            "https://www.aytovillaviciosadeodon.es/es/areas-y-servicios/servicios-tecnicos/urbanismo",
        )


if __name__ == "__main__":
    unittest.main()
