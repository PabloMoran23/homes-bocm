import unittest
from urllib.request import Request

from municipio.adapters.beas_de_granada import parse_archive_article, parse_archive_page
from municipio.gestiona_board import read_board


def _row(document_id: str, title: str, category: str = "Anuncios") -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="https://beasdegranada.sedelectronica.es/preview-document/{document_id}">{title}</a>'
        f'</td><td class="class_boardCategory">{category}</td>'
        '<td class="class_dateFrom">01/12/2026</td></tr>'
    )


class BeasDeGranadaParserTests(unittest.TestCase):
    def test_archive_captures_non_urbanism_employment_notice(self):
        article = """
        <html><main><h1>CONVOCATORIA TRIBUNAL CONCURSO 4 PLAZAS AYUDA A DOMICILIO ESTABILIZACIÓN</h1>
        <p class="fecha">viernes 30 de junio 2023</p><p>Bases del procedimiento de estabilización.</p>
        <a href="/pdflink/es/id/convocatoria.pdf">Descargar en PDF</a></main></html>
        """
        record = parse_archive_article(
            article,
            "https://beasdegranada.es/participacion/anuncios/convocatoria/",
        )
        self.assertIn("4 PLAZAS", record["titulo"])
        self.assertEqual("2023-06-30", record["fecha_publicacion"])
        self.assertEqual(
            "https://beasdegranada.es/pdflink/es/id/convocatoria.pdf",
            record["adjuntos"][0]["url"],
        )
        self.assertTrue(record["id"].startswith("beas-archive-"))

    def test_archive_page_finds_articles_and_next_page(self):
        page = """
        <div class="resultados_listado">
          <a href="/participacion/anuncios/notice-one/">Ir al detalle</a>
        </div><a rel="next" href="/participacion/anuncios/?pagina=2">Siguiente</a>
        """
        notices, pages = parse_archive_page(page, "https://beasdegranada.es/participacion/anuncios/")
        self.assertEqual(
            ["https://beasdegranada.es/participacion/anuncios/notice-one/"], notices
        )
        self.assertEqual(
            ["https://beasdegranada.es/participacion/anuncios/?pagina=2"], pages
        )

    def test_gestiona_reader_follows_multiple_pages(self):
        first = (
            '<table><tbody>' + _row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo")
            + '</tbody></table><a class="more_results" id="pager" '
            'onclick="wicketAjaxGet(\'/next\')">Más publicaciones</a>'
        )
        second = (
            '<ajax-response><component id="items"><![CDATA['
            '<table><tbody>' + _row("00000000-0000-0000-0000-000000000002", "Bando de tráfico")
            + '</tbody></table>]]></component></ajax-response>'
        )
        requested = []

        def fake_fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(
            "https://beasdegranada.sedelectronica.es/board/",
            fetch=fake_fetch,
            sleep=lambda _: None,
            delay_s=0,
        )
        self.assertEqual(2, len(result.anuncios))
        self.assertEqual(1, result.clicks)
        self.assertFalse(result.truncated)
        self.assertEqual("Anuncios", result.anuncios[1]["categoria"])


if __name__ == "__main__":
    unittest.main()
