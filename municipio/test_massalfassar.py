from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board
from municipio.manifest import load_manifest


def _row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Document</a></td></tr>'
    )


class MassalfassarBoardTests(unittest.TestCase):
    def test_manifest_configures_all_notices_and_exact_identity(self):
        manifest = load_manifest("massalfassar")
        self.assertEqual(manifest.nombre, "Massalfassar")
        self.assertEqual(manifest.provincia, "Valencia")
        from municipio.manifest import load_yaml

        raw = load_yaml(manifest.path)
        self.assertEqual(raw["codigo_ine"], "46163")
        self.assertEqual(raw["comunidad_autonoma"], "comunitat-valenciana")
        self.assertEqual(raw["anuncios"]["enabled"], True)
        self.assertEqual(raw["anuncios"]["board_url"], "https://massalfassar.sedelectronica.es/board/")
        self.assertFalse(raw["proyectos"]["enabled"])
        self.assertFalse(raw["licencias"]["enabled"])
        self.assertFalse(raw["schedule"]["enabled"])
        self.assertFalse(raw["geocode"]["jitter_missing"])

    def test_reader_keeps_non_urbanism_notice_and_paginates(self):
        first = (
            '<table>' + _row('11111111-1111-4111-8111-111111111111', 'Edicto de empleo', 'Ocupació pública')
            + '</table><a class="more_results" id="pager" onclick="wicketAjaxGet(\'/next\')">More</a>'
        )
        second = (
            '<ajax-response>'
            '<component id="table"><![CDATA[' + _row(
                '22222222-2222-4222-8222-222222222222', 'Aviso de planeamiento', 'Urbanisme'
            ) + ']]></component>'
            '<component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component>'
            '</ajax-response>'
        )
        pages = iter((first, second))
        requests = []

        def fetch(request):
            requests.append(request.full_url)
            return next(pages)

        result = read_board(
            "https://massalfassar.sedelectronica.es/board/",
            fetch=fetch,
            sleep=lambda _: None,
            delay_s=0,
        )
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["categoria"], "Ocupació pública")
        self.assertEqual(result.anuncios[1]["categoria"], "Urbanisme")
        self.assertEqual(len({row["id"] for row in result.anuncios}), 2)


if __name__ == "__main__":
    unittest.main()
