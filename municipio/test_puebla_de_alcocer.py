import unittest
from urllib.parse import urlparse, parse_qs

from municipio.adapters.puebla_de_alcocer import (
    BANDOMOVIL_URL,
    BOP_URL,
    PueblaDeAlcocerAdapter,
    parse_bandomovil_page,
    parse_bop_page,
    parse_sitex_inventory,
)


def bando_card(notice_id, title, posted, category="Info General", description="Detalle"):
    return f'''<li><a title="{title}" href="web_widget.php?municipio=puebladealcocer&amp;sec=Bando&amp;id={notice_id}">
    <h6>{title}</h6><article><p>{description}</p></article>
    <span><p>{posted}</p></span><span><p>{category}</p></span></a></li>'''


class PueblaDeAlcocerAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved_with_source_metadata(self):
        html = "<ul>" + bando_card(
            "123456", "Convocatoria de empleo público", "04-Diciembre-2026 13:33", "Empleo", "Plazo de inscripción abierto"
        ) + "</ul>"
        rows = parse_bandomovil_page(html, BANDOMOVIL_URL)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["titulo"], "Convocatoria de empleo público")
        self.assertEqual(row["fecha_publicacion"], "2026-12-04")
        self.assertEqual(row["categoria"], "Empleo")
        self.assertEqual(row["descripcion"], "Plazo de inscripción abierto")
        self.assertTrue(row["url"].startswith("https://www.bandomovil.com/"))
        self.assertIn("bandomovil", row["id"])

    def test_archive_pagination_visits_every_discovered_page(self):
        page1 = """<a href='?municipio=puebladealcocer&pag=2'>2</a>
        <a href='?municipio=puebladealcocer&pag=3'>&gt;&gt;</a>""" + bando_card(
            "100", "Aviso municipal", "01-Enero-2026 10:00"
        )
        page2 = bando_card("200", "Bases de subvención", "02-Febrero-2026 11:00", "Subvenciones")
        page3 = bando_card("300", "Bando", "03-Marzo-2026 12:00")
        requested = []

        def fake_fetch(url):
            requested.append(url)
            page_number = int(parse_qs(urlparse(url).query).get("pag", ["1"])[0])
            return {1: page1, 2: page2, 3: page3}[page_number]

        rows, visited, truncated = PueblaDeAlcocerAdapter._read_bandomovil(fetch=fake_fetch, expand_details=False)
        self.assertEqual(visited, 3)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 3)
        self.assertEqual(len(requested), 3)
        self.assertEqual([row["titulo"] for row in rows], ["Aviso municipal", "Bases de subvención", "Bando"])

    def test_bop_mirror_extracts_notice_date_and_expediente(self):
        html = '''<ul><li>23-03-26 <a title="[925/2026] Aprobación inicial del reglamento"
        href="https://www.dip-badajoz.es/bop/ventana_anuncio.php?id_anuncio=161641&FechaSolicitada=202603230000">Anuncio</a></li></ul>'''
        rows = parse_bop_page(html, BOP_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-23")
        self.assertEqual(rows[0]["expediente"], "925/2026")
        self.assertEqual(rows[0]["url"], "https://www.dip-badajoz.es/bop/ventana_anuncio.php?id_anuncio=161641&FechaSolicitada=202603230000")

    def test_sitex_inventory_preserves_status_and_explicit_publication_date(self):
        html = '''<ul><li id="enlaceexpediente34266"><span><a title="NNSS - V NORMAS SUBSIDIARIAS DE PLANEAMIENTO MUNICIPAL - (fecha publicación A.D. : 06/11/1993)"
        onclick="addTab('/SITEX/ptofiguras/viewsigcat/34266','Puebla de Alcocer - NNSS')"><img title="Vigente"/>NNSS</a></span></li></ul>'''
        rows = parse_sitex_inventory(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["estado_planeamiento"], "Vigente")
        self.assertEqual(rows[0]["fecha_publicacion"], "1993-11-06")
        self.assertEqual(rows[0]["url"], "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/34266")


if __name__ == "__main__":
    unittest.main()
