import unittest

from municipio.adapters.los_molares import BOARD, LosMolaresAyuntamientoAdapter, parse_page


def _page(reference: str, title: str, next_url: str = "") -> str:
    next_link = f'<a href="{next_url}">Siguiente</a>' if next_url else ""
    return f'''<table id="row"><tbody><tr>
      <td class="hidden">41063</td><td>{reference}</td><td>Anuncio oficial</td>
      <td>/tablon-1.0/servlet/obtenerAnuncio?idAnuncio={reference}</td><td></td>
      <td>{title}</td><td>AYUNTAMIENTO</td><td>09/02/2025 13:15:00</td>
      <td>C</td><td>hash-{reference}</td><td>28/02/2025</td><td></td>
    </tr></tbody></table>{next_link}'''


class LosMolaresBoardTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_and_explicit_dates(self):
        document = _page("44", "Convocatoria de empleo público") + "<span>Registros: 1, mostrando todos</span>"
        rows, next_url, total = parse_page(document, BOARD)
        self.assertIsNone(next_url)
        self.assertEqual(total, 1)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-02-09")
        self.assertEqual(rows[0]["fecha_fin"], "2025-02-28")
        self.assertEqual(rows[0]["id"], "los-molares-edict-41063-44")

    def test_reader_follows_all_pages_and_deduplicates(self):
        second = "https://sede.losmolares.es/tablon-1.0/do/entradaPublica?page=2"
        first_html = _page("1", "Bando de fiestas", second)
        second_html = _page("2", "Aprobación inicial del presupuesto")

        class Response:
            def __init__(self, content, url):
                self.content, self.url, self.encoding = content.encode("iso-8859-1"), url, "iso-8859-1"
            def raise_for_status(self):
                pass

        class Session:
            headers = {}
            def __init__(self):
                self.urls = []
            def get(self, url, timeout):
                self.urls.append(url)
                return Response(first_html if len(self.urls) == 1 else second_html, url)

        adapter = LosMolaresAyuntamientoAdapter("los-molares")
        session = Session()
        # Replace the network session with a deterministic two-page fixture.
        import unittest.mock
        with unittest.mock.patch("municipio.adapters.los_molares.requests.Session", return_value=session):
            result = adapter.read_anuncios(BOARD)
        self.assertEqual(session.urls, [BOARD, second])
        self.assertEqual([r["documento_id"] for r in result.anuncios], ["1", "2"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
