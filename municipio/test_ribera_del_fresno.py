import unittest
from urllib.parse import urlparse

from municipio.adapters.ribera_del_fresno import (
    parse_archive_page,
    parse_planning_inventory,
    enrich_planning_record,
    read_municipal_archive,
)
from municipio.gestiona_board import parse_rows


class RiberaDelFresnoAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_category_and_procedure(self):
        html = '''<table><tr><td class="class_name">Anuncio convocatoria Pleno</td>
        <td class="class_folderCode">EXP-7</td><td class="class_folderName">Procedimiento Genérico</td>
        <td class="class_boardCategory">Órganos de gobierno</td><td class="class_description">Sesión ordinaria</td>
        <td class="class_dateFrom">02/12/2026</td><td><a href="/plenos/preview-document/12345678-1234-1234-1234-123456789abc">Ver</a></td></tr></table>'''
        rows = parse_rows(html, "https://riberadelfresno.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Órganos de gobierno")
        self.assertEqual(rows[0]["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")

    def test_archive_pagination_visits_every_exposed_page(self):
        first_url = "https://riberadelfresno.es/tablon.php?ini=0"
        second_url = "https://riberadelfresno.es/tablon.php?ini=10"
        pages = {
            first_url: '''<h1>Tablón de Anuncios</h1><ul class="link-list">
                <li><a href="ver.php?pag=1"><span>10-01-2024</span><span>Convocatoria de pleno ordinario</span></a></li>
                </ul><a href="/tablon.php?ini=0">1</a><a href="/tablon.php?ini=10">2</a>''',
            second_url: '''<h1>Tablón de Anuncios</h1><ul class="link-list">
                <li><a href="ver.php?pag=2"><span>11-01-2024</span><span>Aviso de corte de agua</span></a></li>
                </ul><a href="/tablon.php?ini=0">1</a><a href="/tablon.php?ini=10">2</a>''',
            "https://riberadelfresno.es/ver.php?pag=1": "<html>Documento del anuncio</html>",
            "https://riberadelfresno.es/ver.php?pag=2": "<html>Documento del anuncio</html>",
        }
        visited = []

        def fake_fetch(url):
            visited.append(url)
            return pages[url]

        result = read_municipal_archive(first_url, fetch=fake_fetch, sleep=lambda _: None)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertIn(second_url, visited)
        self.assertEqual(result.anuncios[1]["titulo"], "Aviso de corte de agua")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2024-01-11")

    def test_archive_parser_extracts_explicit_date(self):
        rows, pages = parse_archive_page(
            '<h1>Tablón de Anuncios</h1><ul class="link-list"><li><a href="ver.php?pag=8">'
            '<span>09-05-2024</span><span>Aprobación de presupuesto</span></a></li></ul>',
            "https://riberadelfresno.es/tablon.php?ini=0",
        )
        self.assertEqual(pages, [])
        self.assertEqual(rows[0]["fecha_publicacion"], "2024-05-09")
        self.assertEqual(rows[0]["titulo"], "Aprobación de presupuesto")

    def test_planning_inventory_keeps_only_exact_municipality_rows(self):
        html = '''<table><tr><td>BA/001/2022</td><td>25/01/2022</td><td>NNSS.M-015</td>
        <td>Ribera del Fresno</td><td>Vigente</td><td><a href="/SITEX/planeamiento?ptofigura=39940">ver</a></td></tr>
        <tr><td>BA/002/2022</td><td>27/01/2022</td><td>PGM.M-002</td><td>Badajoz</td><td>Vigente</td>
        <td><a href="/SITEX/planeamiento?ptofigura=39941">ver</a></td></tr></table>'''
        rows = parse_planning_inventory(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["codigo_ine"], "06113")
        self.assertEqual(rows[0]["fecha_registro"], "2022-01-25")
        self.assertEqual(urlparse(rows[0]["url"]).hostname, "sitex.juntaex.es")

    def test_planning_detail_preserves_official_name_and_explicit_dates(self):
        record = {"id": "ribera-del-fresno-sitex-39940", "titulo": "generic"}
        html = '''<table class="juntaex"><tr><th>Figura urbanística</th><td>Modificación puntual nº 10 NNSS</td></tr>
        <tr><th>Estado</th><td>Vigente</td></tr><tr><th>Fecha AD</th><td>29/07/2021</td></tr>
        <tr><th>Fecha de publicación AD</th><td>26/08/2021</td></tr></table>'''
        detail = "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/39940"
        enrich_planning_record(html, record, detail)
        self.assertEqual(record["titulo"], "Modificación puntual nº 10 NNSS")
        self.assertEqual(record["fecha_aprob"], "2021-07-29")
        self.assertEqual(record["fecha_publicacion"], "2021-08-26")


if __name__ == "__main__":
    unittest.main()
