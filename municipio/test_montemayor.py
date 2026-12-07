import unittest

from municipio.adapters.montemayor import (
    PARTICIPACION_URL,
    parse_participation_page,
    read_participation_pages,
)


class MontemayorNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_keeps_source_metadata_and_attachments(self):
        html = '''<table><tr><td>
          <p><strong>Ordenanza reguladora de animales</strong> (Aprobación inicial)</p>
          <p><a href="https://e-admin.eprinsa.es/montemayor/firmadigital/generarResguardo?pCsv=abc&pFechaInsercion=05-05-2021%2008:42:29">Anuncio</a> |
          <a href="https://montemayor.es/ordenanza.pdf">Publicación</a> |
          <a href="https://bop.dipucordoba.es/show/20210517/announcement/1753">BOP</a></p>
        </td></tr></table>'''
        rows = parse_participation_page(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Ordenanza reguladora de animales (Aprobación inicial)")
        self.assertEqual(rows[0]["fecha_publicacion"], "2021-05-05")
        self.assertEqual([a["titulo"] for a in rows[0]["adjuntos"]], ["Publicación", "BOP"])

    def test_follows_all_official_pages_and_deduplicates(self):
        page1 = '''<p><strong>Bando municipal</strong></p><p><a href="/bando.pdf">Anuncio</a></p>
          <a rel="next" href="?page=2">Siguiente</a>'''
        page2 = '''<p><strong>Convocatoria de empleo</strong></p><p><a href="/empleo.pdf">Anuncio</a></p>'''
        pages = {
            PARTICIPACION_URL: page1,
            "https://montemayor.es/ciudadano/participacion-ciudadana/?page=2": page2,
        }
        visited = []

        def fake_fetch(url):
            visited.append(url)
            return pages[url], url

        rows, clicks, truncated = read_participation_pages(fake_fetch)
        self.assertEqual(visited, list(pages))
        self.assertEqual(clicks, 1)
        self.assertFalse(truncated)
        self.assertEqual([r["titulo"] for r in rows], ["Bando municipal", "Convocatoria de empleo"])


if __name__ == "__main__":
    unittest.main()
