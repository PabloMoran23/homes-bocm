import unittest
from unittest.mock import patch

from municipio.adapters.socuellamos import (
    SocuellamosAyuntamientoAdapter,
    _legacy_records,
    parse_planning_inventory,
)
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Avisos generales</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">04/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class SocuellamosAdapterTests(unittest.TestCase):
    def test_notice_parser_keeps_non_urbanism_notice_and_explicit_metadata(self):
        page = (
            '<table><tbody>'
            + _row("11111111-1111-1111-1111-111111111111", "Aviso de horario de biblioteca", "Avisos")
            + "</tbody></table>"
        )
        result = read_board(
            "https://socuellamos.sedelectronica.es/board/",
            fetch=lambda request: page,
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["titulo"], "Aviso de horario de biblioteca")
        self.assertEqual(result.anuncios[0]["categoria"], "Avisos")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-04")
        self.assertIn("sedelectronica.es/preview-document/", result.anuncios[0]["url"])

    def test_shared_gestiona_reader_follows_next_page(self):
        first = (
            '<table><tbody>'
            + _row("22222222-2222-2222-2222-222222222222", "Bando de tráfico", "Anuncios")
            + '</tbody></table><a class="more_results" '
              'href="/board/next" onclick="wicketAjaxGet(\'/board/next\')">Mostrar más</a>'
        )
        second = (
            '<table><tbody>'
            + _row("33333333-3333-3333-3333-333333333333", "Corte de agua", "Servicios")
            + "</tbody></table>"
        )

        def fetch(request):
            return first if request.full_url.endswith("/board/") else second

        result = read_board("https://socuellamos.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Bando de tráfico", "Corte de agua"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)

    def test_legacy_rows_preserve_source_links_and_dates(self):
        html = ('<table><tr class="rich-table-row">'
                '<td class="rich-table-cell">Información de biblioteca</td>'
                '<td class="rich-table-cell">Descripción pública</td>'
                '<td class="rich-table-cell">Ayuntamiento</td>'
                '<td class="rich-table-cell">Avisos</td>'
                '<td class="rich-table-cell">04 Dec 2026 → 14 Dec 2026</td></tr></table>')
        rows = _legacy_records(html, "https://etablon.dipucr.es:4443/eTablon/tablon.jsf?entidad=026")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_inicio"], "2026-12-04")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-14")
        self.assertEqual(rows[0]["categoria"], "Avisos")

    def test_planning_inventory_skips_heading_and_normalizes_explicit_approval_date(self):
        html = (
            "<table><tr><th>Nº</th><th>NOMBRE</th><th>APROBACIÓN</th></tr>"
            "<tr><td>1</td><td>Modificación de normas</td><td>APROBACIÓN DEFINITIVA CPU 18/10/00</td></tr></table>"
        )
        rows = parse_planning_inventory(html, "https://www.socuellamos.es/modificaciones-de-las-normas-subsidiarias")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_aprob"], "2000-10-18")
        self.assertEqual(rows[0]["aprobacion_texto"], "APROBACIÓN DEFINITIVA CPU 18/10/00")

    def test_adapter_uses_shared_reader_and_reports_legacy_gap(self):
        current = type("Result", (), {"anuncios": [{"id": "current-1"}], "clicks": 2, "truncated": False})()
        adapter = SocuellamosAyuntamientoAdapter("socuellamos", {"legacy_board_url": "https://legacy.test/"})
        with patch("municipio.adapters.socuellamos.read_board", return_value=current), patch(
            "municipio.adapters.socuellamos.requests.Session.get",
            side_effect=__import__("requests").ConnectionError("unavailable"),
        ):
            result = adapter.read_anuncios("https://socuellamos.sedelectronica.es/board/")
        self.assertEqual([row["id"] for row in result.anuncios], ["current-1"])
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
