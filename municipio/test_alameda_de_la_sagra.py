import unittest
from unittest.mock import patch

from municipio.adapters.alameda_de_la_sagra import (
    AlamedaDeLaSagraAdapter,
    parse_bandomovil_notice,
    parse_notice_posts,
    parse_planning_documents,
)
from municipio.gestiona_board import BoardResult


class Response:
    def __init__(self, data, url, headers=None, text=""):
        self._data = data
        self.url = url
        self.headers = headers or {}
        self.text = text

    def raise_for_status(self):
        return None

    def json(self):
        return self._data


class AlamedaAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = AlamedaDeLaSagraAdapter("alameda-de-la-sagra")

    def test_keeps_non_urbanism_notice_and_original_metadata(self):
        row = parse_notice_posts([{
            "id": 71,
            "date": "2026-03-04T10:20:00",
            "link": "https://alamedadelasagra.es/convocatoria-empleo/",
            "title": {"rendered": "Convocatoria de empleo"},
            "content": {"rendered": '<p>Proceso selectivo municipal.</p><a href="https://alamedadelasagra.es/wp-content/uploads/2026/03/bases.pdf">Bases</a>'},
            "excerpt": {"rendered": ""},
            "categories": [41],
        }], {41: "Ofertas de empleo"})[0]
        self.assertEqual(row["titulo"], "Convocatoria de empleo")
        self.assertEqual(row["categoria"], "Ofertas de empleo")
        self.assertEqual(row["fecha_publicacion"], "2026-03-04")
        self.assertEqual(row["adjuntos"], [{"titulo": "Bases", "url": "https://alamedadelasagra.es/wp-content/uploads/2026/03/bases.pdf"}])
        self.assertTrue(row["id"].startswith("alameda-wp-"))

    @patch("municipio.adapters.alameda_de_la_sagra.read_board")
    @patch("municipio.adapters.alameda_de_la_sagra.requests.get")
    def test_reads_all_pages_and_unions_gestiona(self, get, read):
        read.return_value = BoardResult(
            board_url="https://alamedadelasagra.sedelectronica.es/board/",
            anuncios=[{"id": "gestiona-test", "titulo": "Anuncio de información pública urbanística"}],
            clicks=1,
            truncated=False,
        )
        category = [{"id": 41, "name": "Ofertas de empleo"}, {"id": 40, "name": "Bandos"}]
        first_posts = [{
            "id": 801, "date": "2026-05-01T10:00:00", "link": "https://alamedadelasagra.es/bando-general/",
            "title": {"rendered": "Aviso de servicio municipal"}, "content": {"rendered": "<p>Horario especial.</p>"}, "categories": [41],
        }]
        second_posts = [{
            "id": 802, "date": "2026-04-15T10:00:00", "link": "https://alamedadelasagra.es/bando-tributario/",
            "title": {"rendered": "Bando tributario"}, "content": {"rendered": "<p>Información tributaria.</p>"}, "categories": [40],
        }]

        def response_for(url, params=None, **kwargs):
            if "/categories" in url:
                return Response(category, url)
            if "bandomovil.com" in url:
                return Response(None, url, text='<h1>Aviso</h1><p>Texto</p>')
            page = params["page"]
            return Response(first_posts if page == 1 else second_posts,
                            f"{url}?per_page=100&page={page}&status=publish",
                            {"X-WP-TotalPages": "2"} if page == 1 else {})

        get.side_effect = response_for
        result = self.adapter.read_anuncios("https://alamedadelasagra.sedelectronica.es/board/")
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 3)  # Gestiona continuation plus two archive pages.
        ids = {row["id"] for row in result.anuncios}
        self.assertEqual(ids - {value for value in ids if value.startswith("alameda-bandomovil-")},
                         {"gestiona-test", "alameda-wp-801", "alameda-wp-802"})
        self.assertEqual(sum(value.startswith("alameda-bandomovil-") for value in ids), 1)
        self.assertEqual([call.kwargs["params"]["page"] for call in get.call_args_list if "/posts" in call.args[0]], [1, 2])

    def test_planning_documents_have_no_invented_dates_or_geometry(self):
        rows = parse_planning_documents('''<main><h2>Planeamiento vigente</h2>
            <a href="https://alamedadelasagra.es/wp-content/uploads/2025/09/plan.pdf">Plan parcial</a></main>''')
        self.assertEqual(len(rows), 1)
        self.assertIsNone(rows[0]["fecha_publicacion"])
        self.assertIsNone(rows[0]["geometry"])
        self.assertEqual(rows[0]["url_documento"], "https://alamedadelasagra.es/wp-content/uploads/2025/09/plan.pdf")

    def test_bandomovil_preserves_explicit_date_and_attachment(self):
        row = parse_bandomovil_notice('''<h1>Aviso municipal</h1><h3>Medio Ambiente</h3>
            <p>30-Enero-2021 10:05</p><p>Texto del anuncio.</p>
            <a href="https://www.bandomovil.com/userFiles/a.pdf">Documento</a>''')
        self.assertEqual(row["fecha_publicacion"], "2021-01-30")
        self.assertEqual(row["categoria"], "Medio Ambiente")
        self.assertEqual(row["adjuntos"][0]["url"], "https://www.bandomovil.com/userFiles/a.pdf")


if __name__ == "__main__":
    unittest.main()
