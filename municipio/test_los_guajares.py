import unittest

from municipio.adapters.los_guajares import parse_archive_index, parse_archive_notice
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://losguajares.sedelectronica.es/board/"


def row(doc_id, title, category="Anuncios"):
    return (
        '<table><tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Administración Electrónica</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">' + title + '</td>'
        '<td class="class_dateFrom">21/01/2025</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr></table>'
    )


class LosGuajaresBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = row("f8c7a37f-8036-4403-9530-ab426c8c1de1", "LISTA DEFINITIVA DE CANDIDATOS A JURADO", "Anuncios")
        records = parse_rows(html, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "LISTA DEFINITIVA DE CANDIDATOS A JURADO")
        self.assertEqual(records[0]["categoria"], "Anuncios")
        self.assertEqual(records[0]["fecha_publicacion"], "2025-01-21")
        self.assertTrue(records[0]["id"].startswith("gestiona-"))

    def test_official_archive_pages_preserve_date_and_attachment(self):
        index = '<a href="/participacion/anuncios/Convocatoria-Pleno-Ordinario/">Ir al detalle</a>'
        links = parse_archive_index(index)
        self.assertEqual(links, ["https://www.losguajares.es/participacion/anuncios/Convocatoria-Pleno-Ordinario/"])
        detail = (
            '<html><h1>Convocatoria Pleno Ordinario</h1><p>jueves 20 de julio 2023</p>'
            '<a href="/pdflink/abc/Convocatoria.pdf">Descargar en PDF</a>'
            '<a href="https://losguajares.sedelectronica.es/board?x=abc">Ver anuncio</a></html>'
        )
        record = parse_archive_notice(detail, links[0])
        self.assertEqual(record["fecha_publicacion"], "2023-07-20")
        self.assertEqual(record["adjuntos"], ["https://www.losguajares.es/pdflink/abc/Convocatoria.pdf"])
        self.assertEqual(len(record["enlaces_anuncio"]), 1)

    def test_reader_collects_multiple_pages(self):
        first = row("11111111-1111-4111-8111-111111111111", "Convocatoria de pleno") + (
            """<a class="more_results" href="#" onclick='wicketAjaxGet("/next")'>Mostrar más</a>"""
        )
        second = row("22222222-2222-4222-8222-222222222222", "Anuncio de padrón")
        pages = iter([first, second])
        result = read_board(BOARD, fetch=lambda request: next(pages), delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Convocatoria de pleno", "Anuncio de padrón"])


if __name__ == "__main__":
    unittest.main()
