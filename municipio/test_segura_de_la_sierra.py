import unittest

from municipio.adapters.segura_de_la_sierra import parse_notice_archive, parse_planning_groups
from municipio.gestiona_board import read_board


def row(title, doc_id, category, date):
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class SeguraDeLaSierraTests(unittest.TestCase):
    def test_reads_non_urbanism_notices_and_follows_pagination(self):
        board = "https://seguradelasierra.sedelectronica.es/board"
        first = (
            '<table>' + row("BANDO HORARIO NAVIDAD", "11111111-1111-4111-8111-111111111111", "Bandos", "04/12/2026") + '</table>'
            "<div id=\"pager\"><a class=\"more_results\" onclick=\"wicketAjaxGet('/next',null)\">Mostrar más</a></div>"
        )
        second = '<ajax-response>' + row(
            "ACTA BAREMACIÓN BOLSA ESCUELA INFANTIL",
            "22222222-2222-4222-8222-222222222222", "Anuncios", "05/11/2026",
        ) + '</ajax-response>'
        requests = []

        def fetch(request):
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(board, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], [
            "BANDO HORARIO NAVIDAD", "ACTA BAREMACIÓN BOLSA ESCUELA INFANTIL",
        ])
        self.assertEqual(result.anuncios[0]["categoria"], "Bandos")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-04")
        self.assertTrue(all(x["url"].startswith("https://") for x in result.anuncios))

    def test_planning_inventory_groups_keep_source_counts_without_dates(self):
        page = '''<a class="gIconLink exp">DSU Segura de la Sierra 1979 <span>( 6 )</span></a>
                   <a class="gIconLink exp">POU Cortijos Nuevos 2025 <span>( 27 )</span></a>'''
        groups = parse_planning_groups(page)
        self.assertEqual([g["titulo"] for g in groups], [
            "DSU Segura de la Sierra 1979", "POU Cortijos Nuevos 2025",
        ])
        self.assertEqual([g["documentos_en_fuente"] for g in groups], [6, 27])
        self.assertTrue(all("fecha" not in g for g in groups))
        self.assertEqual(len({g["id"] for g in groups}), 2)

    def test_notice_archive_preserves_dates_and_next_page(self):
        page = '''<div class="item post"><h2><a href="/bando-prueba/">Bando de prueba</a>
                   <p><span class="post-date">23 de noviembre de 2026</span>
                   <p class="teaser">Aviso municipal para la población</p></h2></div>
                   <a href="https://seguradelasierra.org/category/avisos-y-bandos/page/2/">Siguientes</a>'''
        rows, next_page = parse_notice_archive(page)
        self.assertEqual(rows[0]["titulo"], "Bando de prueba")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-23")
        self.assertEqual(rows[0]["url"], "https://seguradelasierra.org/bando-prueba/")
        self.assertEqual(next_page, "https://seguradelasierra.org/category/avisos-y-bandos/page/2/")


if __name__ == "__main__":
    unittest.main()
