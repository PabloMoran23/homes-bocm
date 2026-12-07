import json
import tempfile
import unittest
from pathlib import Path

from municipio.anuncios_runner import update
from municipio.gestiona_board import BoardResult, read_board
from municipio.manifest import load_manifest
from municipio.adapters.vegas_del_condado import VegasDelCondadoAyuntamientoAdapter


def _row(doc, title, category="Anuncios"):
    return (f'<tr><td class="class_name">{title}</td>'
            '<td class="class_folderCode">EXP-1</td>'
            '<td class="class_folderName">Procedimiento municipal</td>'
            f'<td class="class_boardCategory">{category}</td>'
            '<td class="class_description">Detalle</td>'
            '<td class="class_dateFrom">05/04/2026</td>'
            f'<td><a href="/preview-document/{doc}">Ver</a></td></tr>')


class VegasDelCondadoTests(unittest.TestCase):
    def test_project_parser_keeps_official_plan_items_without_dates(self):
        source = ('<a href="/docs/nnss.pdf">Documento PDF</a>'
                  '<a href="https://dipuleon.es/plan?id=2">Modificación Puntual Nº 6 Normas Urbanísticas</a>'
                  '<a href="https://dipuleon.es/plan?id=3">Aprobación Inicial Plan Especial de Regularización del Area SRAI- 1</a>')
        rows = VegasDelCondadoAyuntamientoAdapter.parse_projects(source)
        self.assertEqual(len(rows), 3)
        self.assertTrue(all(row["fecha"] is None for row in rows))
        self.assertTrue(rows[1]["url_documento"].startswith("https://dipuleon.es/"))

    def test_shared_board_reader_captures_non_urbanism_and_paginates(self):
        board = "https://vegasdelcondado.sedelectronica.es/board/"
        first = (_row("11111111-1111-4111-8111-111111111111", "Oferta de empleo") +
                 '<a class="more_results" id="pager" onclick="wicketAjaxGet(\'/next\')">Más</a>')
        second = '<ajax-response>' + _row("22222222-2222-4222-8222-222222222222", "Subvención para actividades") + '</ajax-response>'

        def fake_fetch(request):
            if request.full_url == board:
                return first
            self.assertEqual(request.full_url, "https://vegasdelcondado.sedelectronica.es/next")
            return second

        result = read_board(board, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["titulo"], "Subvención para actividades")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-04-05")

    def test_anuncios_update_writes_to_local_evidence(self):
        manifest = load_manifest("vegas-del-condado")
        with tempfile.TemporaryDirectory() as temp:
            manifest._output_dir = Path(temp)

            def read_fixture(url, **settings):
                self.assertEqual(url, "https://vegasdelcondado.sedelectronica.es/board/")
                return BoardResult(url, [{"id": "test-1", "titulo": "Oferta"}], 0, False)

            result = update(manifest, read=read_fixture)
            self.assertEqual(result["status"], "ok")
            rows = [json.loads(line) for line in (Path(temp) / "anuncios.jsonl").read_text().splitlines()]
            self.assertEqual(rows[0]["clase"], "pendiente")


if __name__ == "__main__":
    unittest.main()
