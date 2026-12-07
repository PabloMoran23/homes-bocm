"""Deterministic tests for Mayorga's shared Gestiona board configuration."""
import unittest

from municipio.adapters.mayorga import parse_bopva_feed
from municipio.gestiona_board import read_board


BOARD = "https://mayorga.sedelectronica.es/board/"


def row(doc_id, title, category="Anuncios", date="04/12/2026"):
    return f'''<tr><td class="class_name"><a href="https://mayorga.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
<td class="class_folderCode">EXP-01</td><td class="class_folderName">Procedimiento municipal</td>
<td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
<td class="class_dateFrom">{date}</td></tr>'''


class MayorgaBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notice(self):
        first = (
            '<table class="AdvertisementBoardListPanel">'
            + row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Empleo")
            + '</table><a class="more_results" id="pager" '
              'href="https://mayorga.sedelectronica.es/board/?ajax=next" '
              'onclick="wicketAjaxGet(\'https://mayorga.sedelectronica.es/board/?ajax=next\')">Más</a>'
        )
        second_html = (
            '<table class="AdvertisementBoardListPanel">'
            + row("00000000-0000-0000-0000-000000000002", "Aprobación inicial del presupuesto", "Hacienda")
            + '</table>'
        )
        second = (
            '<ajax-response><component id="pager">'
            + second_html.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            + '&lt;a class="more_results" id="pager" style="display:none"&gt;&lt;/a&gt;'
            + '</component></ajax-response>'
        )
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        employment = next(a for a in result.anuncios if a["titulo"] == "Convocatoria de empleo")
        self.assertEqual(employment["categoria"], "Empleo")
        self.assertEqual(employment["fecha_publicacion"], "2026-12-04")
        self.assertTrue(employment["url"].startswith("https://mayorga.sedelectronica.es/preview-document/"))

    def test_parses_municipal_gazette_archive_and_marks_500_item_cap(self):
        items = "".join(
            f"<item><title>Aviso {i}</title><link>https://bop.sede.diputaciondevalladolid.es/boletines/2026/marzo/02/BOPVA-A-2026-{i:05d}.pdf</link><category>III.-ADMINISTRACIÓN LOCAL</category></item>"
            for i in range(500)
        )
        xml = f"<rss><channel>{items}</channel></rss>"

        result = parse_bopva_feed(xml)

        self.assertEqual(len(result.anuncios), 500)
        self.assertTrue(result.truncated)
        self.assertEqual(result.anuncios[0]["id"], "bopva-mayorga-bopva-a-2026-00000")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-03-02")
        self.assertEqual(result.anuncios[0]["categoria_boletin"], "III.-ADMINISTRACIÓN LOCAL")


if __name__ == "__main__":
    unittest.main()
