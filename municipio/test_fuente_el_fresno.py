"""Deterministic tests for Fuente el Fresno's shared Gestiona notice reader."""
import unittest
from urllib.request import Request

from municipio.adapters.fuente_el_fresno import parse_archive_page
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://fuenteelfresno.sedelectronica.es/board/"


def row(document_id, title, category="Anuncios"):
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-1</td>
    <td class="class_folderName">Procedimiento de prueba</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Descripción</td>
    <td class="class_dateFrom">01/12/2026</td>
    <td><a href="/preview-document/{document_id}">Documento</a></td></tr>'''


def page(record, more=""):
    return '<table>' + record + '</table>' + more


class FuenteElFresnoTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        parsed = parse_rows(page(row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Empleo Público")), BOARD)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["titulo"], "Convocatoria de empleo")
        self.assertEqual(parsed[0]["categoria"], "Empleo Público")
        self.assertEqual(parsed[0]["fecha_publicacion"], "2026-12-01")
        self.assertIn("/preview-document/", parsed[0]["url"])

    def test_official_archive_entry_and_pagination_link(self):
        html = """<article class="post"><h2 class="entry-title"><a href="/aviso-padron/">Notificación de padrón</a></h2><time datetime="2026-11-12T10:00:00+00:00"></time><a href="/wp-content/aviso.pdf">PDF</a></article><a class="nav-previous" href="/bando-informativo/page/2/">← Anterior</a>"""
        rows, following = parse_archive_page(html, "https://fuenteelfresno.es/bando-informativo/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Notificación de padrón")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-12")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://fuenteelfresno.es/wp-content/aviso.pdf")
        self.assertEqual(following, "https://fuenteelfresno.es/bando-informativo/page/2/")

    def test_reads_more_than_one_page(self):
        doc1 = "00000000-0000-0000-0000-000000000001"
        doc2 = "00000000-0000-0000-0000-000000000002"
        first = page(row(doc1, "Aviso municipal"), """<a class=\"more_results\" onclick=\"wicketAjaxGet('/board/?wicket:interface=:1:more')\">Mostrar más</a>""")
        second = page(row(doc2, "Aprobación de ordenanza"))
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            if len(calls) == 1:
                return first
            return second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)  # final response has no continuation link
        self.assertEqual(result.anuncios[1]["titulo"], "Aprobación de ordenanza")


if __name__ == "__main__":
    unittest.main()
