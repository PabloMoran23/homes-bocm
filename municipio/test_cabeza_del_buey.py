from __future__ import annotations

import unittest

from municipio.adapters.cabeza_del_buey import (
    CabezaDelBueyAdapter,
    parse_municipal_archive,
    parse_municipal_atom,
    parse_municipal_bop,
)


class CabezaDelBueyArchiveTests(unittest.TestCase):
    def test_non_urban_notice_and_pagination_are_preserved(self):
        first = '''<html><body><h1>Tablón de Anuncios</h1>
        <ul><li><a href="/ver.php?pag=2618">30-11-2026.Prueba rápida VIH, Gratuita y confidencial</a></li></ul>
        <a href="/tablon.php?ini=10">2</a><a href="/tablon.php?ini=20">3</a></body></html>'''
        second = '''<html><body><h1>Tablón de Anuncios</h1>
        <ul><li><a href="/ver.php?pag=2600">10-11-2026.BARRA SALON COMERCIAL 2026</a></li></ul>
        <a href="/tablon.php?ini=0">Primera</a></body></html>'''
        rows1, pages = parse_municipal_archive(first, "https://cabezadelbuey.es/tablon.php")
        rows2, _ = parse_municipal_archive(second, "https://cabezadelbuey.es/tablon.php?ini=10")
        self.assertEqual(pages, ["https://cabezadelbuey.es/tablon.php?ini=10", "https://cabezadelbuey.es/tablon.php?ini=20"])
        self.assertEqual(rows1[0]["titulo"], "Prueba rápida VIH, Gratuita y confidencial")
        self.assertEqual(rows1[0]["fecha_publicacion"], "2026-11-30")
        self.assertEqual(rows2[0]["titulo"], "BARRA SALON COMERCIAL 2026")
        self.assertTrue(rows2[0]["url"].startswith("https://cabezadelbuey.es/"))

    def test_planning_registry_retains_official_records(self):
        page = '''<table><tr><td>BA/047/2013</td><td>20/06/2013</td>
        <td>NNSS.R-001.M-010</td><td>Cabeza del Buey</td><td>Vigente</td>
        <td><a href="/SITEX/planeamiento?ptofigura=33113">ver</a></td></tr></table>'''
        rows = CabezaDelBueyAdapter.parse_planning_register(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_registro"], "2013-06-20")
        self.assertEqual(rows[0]["expediente"], "BA/047/2013")
        self.assertIn("Cabeza del Buey", rows[0]["municipios"])
        self.assertIn("planeamiento", rows[0]["tipo"])

    def test_atom_channel_keeps_non_urban_notice_and_next_page(self):
        first = '''<feed xmlns="http://www.w3.org/2005/Atom">
        <id>https://cabezadelbuey.es/atomtablon.php</id>
        <link rel="next" href="/atomtablon.php?page=2"/>
        <entry><id>tag:dip-badajoz.es,2026-12-03:2622</id><title>Merconavidad 2026</title>
        <updated>2026-12-02T23:00:00Z</updated>
        <link rel="alternate" href="https://cabezadelbuey.es/ver_txt.php?pag=2622"/>
        <category term="Anuncios"/></entry></feed>'''
        rows, next_pages = parse_municipal_atom(first, "https://cabezadelbuey.es/atomtablon.php")
        self.assertEqual(next_pages, ["https://cabezadelbuey.es/atomtablon.php?page=2"])
        self.assertEqual(rows[0]["titulo"], "Merconavidad 2026")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-03")
        self.assertEqual(rows[0]["categoria"], "Anuncios")

    def test_municipal_bop_archive_parses_non_urban_notice(self):
        page = '''<html><body><h1>Anuncios en el BOP</h1><ul>
        <li>25-11-26 <a href="https://www.dip-badajoz.es/bop/ventana_anuncio.php?id_anuncio=165405&amp;FechaSolicitada=202611250000">[4667/2026] Aprobación definitiva del Reglamento municipal</a></li>
        </ul></body></html>'''
        rows, pages = parse_municipal_bop(page, "https://cabezadelbuey.es/bop.php")
        self.assertEqual(pages, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-25")
        self.assertEqual(rows[0]["expediente"], "4667/2026")
        self.assertTrue(rows[0]["url"].startswith("https://www.dip-badajoz.es/bop/"))


if __name__ == "__main__":
    unittest.main()
