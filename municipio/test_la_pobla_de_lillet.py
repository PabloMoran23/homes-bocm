import unittest

from municipio.adapters.la_pobla_de_lillet import (
    ARCHIVE_2015_2017, LaPoblaDeLilletAdapter, _archive_rows,
)
from municipio.gestiona_board import parse_rows


def archive_page(title, href, date, pages=""):
    return f'''<html><ul class="articlelist"><li class="article-item"><a href="{href}"><p class="subtitle">{title}</p></a><div class="date">{date}</div></li></ul>{pages}</html>'''


class LaPoblaDeLilletTests(unittest.TestCase):
    def test_archive_includes_non_urbanism_notices_and_all_pages(self):
        page1 = archive_page(
            "Convocatòria de sessió de la Junta de Govern Local", 
            "https://www.poblalillet.cat/notices/junta", "10/02/2017",
            '<a aria-label="Pàgina 1" href="?pag=1">1</a><a aria-label="Pàgina 2" href="?pag=2">2</a>')
        page2 = archive_page("Aprovació d'una ordenança fiscal", 
                             "https://www.poblalillet.cat/notices/ordenanca", "03/03/2017")
        calls = []

        def fetch(url):
            calls.append(url)
            if url == ARCHIVE_2015_2017:
                return page1
            if url == ARCHIVE_2015_2017 + "?pag=2":
                return page2
            return '<a href="/media/edicte.pdf">Descarrega document</a>'

        rows, pages, truncated = _archive_rows(ARCHIVE_2015_2017, fetch)
        self.assertEqual(pages, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["fecha_publicacion"], "2017-02-10")
        self.assertEqual(rows[1]["fecha_publicacion"], "2017-03-03")
        self.assertTrue(any("junta" in row["titulo"].lower() for row in rows))
        self.assertEqual(rows[0]["adjuntos"], ["https://www.poblalillet.cat/media/edicte.pdf"])
        self.assertIn(ARCHIVE_2015_2017 + "?pag=2", calls)

    def test_current_board_fields_and_non_urbanism_record(self):
        page = '''<table><tr><td class="class_name"><a href="https://lapobladelillet.eadministracio.cat/preview-document/84fb51ba-f1df-4a6c-ada9-cb10c04042cc">Anunci aprovació inventari de camins</a></td><td class="class_folderCode">492/2026</td><td class="class_folderName">Inventari o Catàleg de Béns</td><td class="class_boardCategory">Anuncis</td><td class="class_description">Inventari de camins públics</td><td class="class_dateFrom">03/12/2026</td></tr></table>'''
        rows = parse_rows(page, "https://lapobladelillet.eadministracio.cat/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["expediente"], "492/2026")
        self.assertEqual(rows[0]["categoria"], "Anuncis")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-03")
        self.assertIn("inventari de camins", rows[0]["titulo"].lower())

    def test_verified_poum_requires_one_rpuc_link_and_invents_no_dates(self):
        html = '''<h1>Pla d'Ordenació Urbanística Municipal (POUM) de LA POBLA DE LILLET</h1><a href="http://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/263332">Documentació del POUM</a>'''
        row = LaPoblaDeLilletAdapter.parse_projects(html)[0]
        self.assertEqual(row["rpuc_id"], "263332")
        self.assertIsNone(row["fecha_aprob"])
        self.assertIsNone(row["geometry"])
        with self.assertRaises(ValueError):
            LaPoblaDeLilletAdapter.parse_projects("<h1>POUM</h1>")


if __name__ == "__main__":
    unittest.main()
