"""Deterministic tests for Soto de la Vega's source adapters."""
import unittest

from municipio.adapters.soto_de_la_vega import parse_planning_inventory, read_municipal_archive
from municipio.gestiona_board import parse_rows, read_board


def _row(title: str, case: str, category: str = "Anuncios") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">' + case + '</td>'
        '<td class="class_folderName">Disposiciones Normativas</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Aviso municipal</td>'
        '<td class="class_dateFrom">07/10/2026</td></tr>'
    )


class SotoDeLaVegaAdapterTests(unittest.TestCase):
    def test_planning_inventory_keeps_official_archive_and_documents(self):
        page = '''<h1>INFORMACIÓN URBANISTICA</h1>
        <p>Revisión de las Normas Urbanísticas. EXPDTE. 266/2023</p>
        <a href="https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?municipio=166">ARCHIVO DE PLANEAMIENTO URBANÍSTICO Y ORDENACIÓN DEL TERRITORIO VIGENTE</a>
        <a href="/wp-content/uploads/normativa.pdf">Normativa Urbanística</a>'''
        [record] = parse_planning_inventory(page)
        self.assertEqual(record["expediente"], "266/2023")
        self.assertEqual(record["fecha_publicacion"], None)
        self.assertTrue(record["url_archivo_planeamiento_vigente"].startswith("https://servicios.jcyl.es/"))
        self.assertEqual(record["documentos"][0]["url"], "https://www.aytosotodelavega.org/wp-content/uploads/normativa.pdf")

    def test_non_urbanism_notice_is_preserved(self):
        [record] = parse_rows(_row("EDICTO COBRANZA 2026", "5/2026"), "https://aytosotodelavega.sedelectronica.es/board/")
        self.assertEqual(record["titulo"], "EDICTO COBRANZA 2026")
        self.assertEqual(record["procedimiento"], "Disposiciones Normativas")
        self.assertEqual(record["categoria"], "Anuncios")
        self.assertEqual(record["fecha_publicacion"], "2026-10-07")

    def test_shared_reader_follows_next_page(self):
        board = "https://aytosotodelavega.sedelectronica.es/board/"
        first = (
            '<table><tbody>' + _row("EDICTO COBRANZA 2026", "5/2026") + '</tbody></table>'
            '<a class="more_results" id="pager" onclick="wicketAjaxGet(\'/next\')">Más</a>'
        )
        second = '<ajax-response><component id="rows"><![CDATA[' + _row("SUBVENCIÓN CULTURAL", "8/2026", "Subvenciones") + ']]></component></ajax-response>'
        responses = iter((first, second))
        result = read_board(board, fetch=lambda request: next(responses), delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"EDICTO COBRANZA 2026", "SUBVENCIÓN CULTURAL"})

    def test_bandos_archive_follows_all_exposed_pages(self):
        first_url = "https://www.aytosotodelavega.org/bandos/"
        second_url = "https://www.aytosotodelavega.org/bandos/page/2/"
        pages = {
            first_url: '<h1>BANDOS</h1><article><h2><a href="https://www.aytosotodelavega.org/bando-a/">BANDO LIMPIEZA</a></h2><div class="wpr-grid-item-date">7 de octubre de 2026</div></article><a class="wpr-load-more-btn" href="/bandos/page/2/">Cargar más</a>',
            second_url: '<h1>BANDOS</h1><article><h2><a href="https://www.aytosotodelavega.org/bando-b/">EDICTO COBRANZA</a></h2></article>',
        }
        rows, pages_visited, truncated = read_municipal_archive(first_url, "Bandos", fetch=pages.__getitem__)
        self.assertEqual(pages_visited, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-10-07")
        self.assertEqual(rows[1]["fecha_publicacion"], None)


if __name__ == "__main__":
    unittest.main()
