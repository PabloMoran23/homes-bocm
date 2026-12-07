import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from municipio.adapters.maruri_jatabe import MaruriJatabeAdapter, parse_news_page


class MaruriJatabeNewsParserTest(unittest.TestCase):
    def test_keeps_non_urban_planning_notice_and_explicit_date(self):
        page = """
        <div class="link-item">
          <h4><a href="/es-ES/Noticias/Paginas/20261119-haurreskola.aspx">
            Convocatoria de empleo municipal
          </a></h4>
          <div class="CSPItemStyleGroup">19/11/2026</div>
          <div class="description">Lista de personas admitidas</div>
        </div>
        """
        rows, next_page = parse_news_page(page)
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo municipal")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-19")
        self.assertEqual(rows[0]["descripcion"], "Lista de personas admitidas")
        self.assertTrue(rows[0]["id"].startswith("maruri-jatabe-notice-"))

    def test_reads_pagination_and_leaves_undocumented_dates_empty(self):
        page = """
        <div class="link-item"><h4><a href="/es-ES/Noticias/Paginas/20261002-actividad.aspx">
        Actividad cultural municipal</a></h4><div class="CSPItemStyleGroup">fecha próxima</div></div>
        <div class="pagination"><a href="default.aspx?page=1">1</a>
          <a href="default.aspx?page=2">2</a><a href="default.aspx?page=2">&gt;</a></div>
        """
        rows, next_page = parse_news_page(page, "https://www.maruri-jatabe.eus/es-ES/Noticias/Paginas/default.aspx?page=1")
        self.assertEqual(next_page, 2)
        self.assertEqual(len(rows), 1)
        self.assertNotIn("fecha_publicacion", rows[0])

    def test_reader_collects_every_page_and_returns_union(self):
        first = """
        <div class="link-item"><h4><a href="/es-ES/Noticias/Paginas/20261101-empleo.aspx">Oferta de empleo</a></h4>
        <div class="CSPItemStyleGroup">01/11/2026</div></div>
        <a href="default.aspx?page=2">&gt;</a>
        """
        second = """
        <div class="link-item"><h4><a href="/es-ES/Noticias/Paginas/20261001-cultura.aspx">Aviso cultural</a></h4>
        <div class="CSPItemStyleGroup">01/10/2026</div></div>
        """

        class Response:
            def __init__(self, text):
                self.text = text

            def raise_for_status(self):
                return None

        def fake_get(url, **kwargs):
            page = int(parse_qs(urlparse(url).query).get("page", ["1"])[0])
            return Response({1: first, 2: second}.get(page, "<html></html>"))

        with patch("municipio.adapters.maruri_jatabe.NEWS_URLS", ("https://www.maruri-jatabe.eus/es-ES/Noticias/Paginas/default.aspx",)), patch(
            "municipio.adapters.maruri_jatabe.requests.get", side_effect=fake_get
        ), patch("municipio.adapters.maruri_jatabe._read_article", side_effect=lambda record: (record, None)):
            result = MaruriJatabeAdapter("maruri-jatabe").read_anuncios(
                "https://www.maruri-jatabe.eus/es-ES/Noticias/Paginas/default.aspx"
            )

        self.assertEqual([row["titulo"] for row in result.anuncios], ["Oferta de empleo", "Aviso cultural"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
