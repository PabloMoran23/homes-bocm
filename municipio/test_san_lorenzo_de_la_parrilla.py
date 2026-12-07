from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.san_lorenzo_de_la_parrilla import (
    PLANNING_URL,
    SanLorenzoDeLaParrillaAdapter,
    parse_planning_inventory,
)
from municipio.gestiona_board import BoardResult, parse_rows


class SanLorenzoDeLaParrillaTests(unittest.TestCase):
    def test_planning_inventory_groups_instrument_and_documents(self):
        document = """
        <a href="/wp-content/uploads/normativa_urbanistica/1_Normativa/DSUO.pdf">Normativa DSUO</a>
        <a href="/wp-content/uploads/normativa_urbanistica/2_Planos/DSUO-plano.pdf">Plano</a>
        <a href="/wp-content/uploads/normativa_urbanistica/3_Modificaciones_puntuales/2004-04-22_MP-2/1_Normativa/MP2.pdf">MP2</a>
        <a href="/wp-content/uploads/normativa_urbanistica/3_Modificaciones_puntuales/2004-04-22_MP-2/2_Planos/MP2-plano.pdf">Plano MP2</a>
        """
        rows = parse_planning_inventory(document)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["codigo_ine"], "16191")
        self.assertIsNone(rows[0]["fecha_aprob"])
        self.assertEqual(len(rows[0]["documentos"]), 2)
        self.assertEqual(rows[1]["titulo"], "Modificación puntual 2 del DSUO de San Lorenzo de la Parrilla")
        self.assertEqual(len(rows[1]["documentos"]), 2)

    def test_rejects_missing_official_planning_inventory(self):
        with self.assertRaises(ValueError):
            parse_planning_inventory("<html><body>sin documentos</body></html>")

    def test_shared_board_reader_preserves_non_urbanism_notices(self):
        expected = BoardResult("https://sanlorenzodelaparrilla.sedelectronica.es/board/", [
            {"id": "gestiona-budget", "titulo": "Anuncio presupuesto 2026", "categoria": "Anuncios",
             "procedimiento": "Elaboración y Aprobación del Presupuesto", "fecha_publicacion": "2026-11-25"},
        ], 0, False)
        adapter = SanLorenzoDeLaParrillaAdapter("san-lorenzo-de-la-parrilla")
        with patch("municipio.adapters.san_lorenzo_de_la_parrilla.read_board", return_value=expected) as reader:
            result = adapter.read_anuncios(expected.board_url)
        reader.assert_called_once()
        self.assertEqual(result.anuncios[0]["titulo"], "Anuncio presupuesto 2026")
        self.assertEqual(result.anuncios[0]["procedimiento"], "Elaboración y Aprobación del Presupuesto")

    def test_notice_parser_keeps_budget_notice_and_source_metadata(self):
        markup = '''<table><tr><td class="class_name">Anuncio presupuesto 2026</td>
        <td class="class_folderCode">415/2026</td>
        <td class="class_folderName">Elaboración y Aprobación del Presupuesto</td>
        <td class="class_boardCategory">Anuncios</td>
        <td class="class_description">Anuncio Presupuesto 2026</td>
        <td class="class_dateFrom">25/11/2026</td>
        <td><a href="https://sanlorenzodelaparrilla.sedelectronica.es/preview-document/074b6a2e-26fc-49a6-9d39-84fea3062fcd">Abrir</a></td>
        </tr></table>'''
        rows = parse_rows(markup, "https://sanlorenzodelaparrilla.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["procedimiento"], "Elaboración y Aprobación del Presupuesto")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-25")
        self.assertIn("/preview-document/", rows[0]["url"])


if __name__ == "__main__":
    unittest.main()
