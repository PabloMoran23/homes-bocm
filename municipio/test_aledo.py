import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.aledo import (
    ARCHIVE_URL,
    BOARD_URL,
    AledoAyuntamientoAdapter,
    parse_experta_board,
    parse_municipal_archive,
    parse_planning_page,
)


def archive_page(page: int, total: int, title: str) -> str:
    return f'''<div class="container_detalle_lista">
      <div><p>Página {page} de {total}</p></div><h2>TABLÓN DE ANUNCIOS</h2>
      <div class="col-md-12"><div class="col-md-12"><p class="negrita">{title}</p></div>
      <div class="col-md-12"><p>Aviso general municipal.</p><a href="docs/{page}.pdf">Documento oficial</a></div></div>
      </div>'''


class FakeResponse:
    def __init__(self, text, url="https://example.test"):
        self.text = text
        self.url = url
        self.status_code = 200
        self.apparent_encoding = "utf-8"

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self):
        self.headers = {}
        self.posts = []

    def get(self, url, **kwargs):
        if "tablonEdictos.do" in url:
            return FakeResponse("<title>Expert@ TABLON DE EDICTOS</title>", url)
        if "pagina=1" in url:
            return FakeResponse(archive_page(1, 2, "Convocatoria de empleo público municipal"), url)
        if "pagina=2" in url:
            return FakeResponse(archive_page(2, 2, "Anuncio de aprobación inicial de ordenanza"), url)
        return FakeResponse(archive_page(1, 1, "Anuncio"), url)

    def post(self, url, data, **kwargs):
        self.posts.append(data)
        return FakeResponse('''<script>
          var listaJS = new Array();
          listaJS[j] = ['7','EXP-1','','','Convocatoria de empleo público municipal','','05/12/2026 10:15','','','PERSONAL','283','EXP-1',''];
          dHtml += "<a onclick=\\\"verDoc(42);\\\"><i></i> Bases de la convocatoria</a>";
          parent.jQuery("#listaTablon").html(dHtml);
        </script>''', url)


class AledoAdapterTests(unittest.TestCase):
    def test_experta_parses_source_metadata_dates_and_attachments(self):
        page = FakeSession().post("", {}).text
        rows = parse_experta_board(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["procedencia"], "PERSONAL")
        self.assertEqual(rows[0]["numero_boletin"], "283")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-05")
        self.assertEqual(rows[0]["adjuntos"][0]["documento_id"], "42")
        self.assertIn("opcion=6", rows[0]["adjuntos"][0]["url"])

    def test_archive_parser_reads_non_urbanism_notice_and_page_count(self):
        rows, pages = parse_municipal_archive(archive_page(1, 2, "Convocatoria de empleo público municipal"), ARCHIVE_URL)
        self.assertEqual(pages, 2)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público municipal")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://www.aledo.es/docs/1.pdf")

    def test_live_reader_walks_every_archive_page_and_clears_date_filters(self):
        fake_session = FakeSession()
        adapter = AledoAyuntamientoAdapter("aledo", {"archive_url": ARCHIVE_URL})
        with patch("municipio.adapters.aledo.requests.Session", return_value=fake_session):
            result = adapter.read_anuncios(BOARD_URL)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 3)  # board POST plus both municipal archive pages
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(fake_session.posts[0]["fechaDesde"], "")
        self.assertEqual(fake_session.posts[0]["fechaHasta"], "")
        self.assertEqual(sum(row["fuente_origen"] == "tablon_municipal_web" for row in result.anuncios), 2)

    def test_planning_inventory_has_no_invented_dates_or_coordinates(self):
        page = '''<h2>APROBACIÓN PROVISIONAL DEL PLAN GENERAL DE ALEDO</h2>
          <a href="docs/oe1.pdf">Ordenación pormenorizada. Casco Urbano de Aledo</a>
          <a href="docs/oe2.pdf">Ordenación estructural. Clasificación de suelo</a>'''
        row = parse_planning_page(page)[0]
        self.assertEqual(row["codigo_ine"], "30006")
        self.assertIsNone(row["fecha_aprob"])
        self.assertIsNone(row["lat"])
        self.assertEqual(len(row["documentos"]), 2)


if __name__ == "__main__":
    unittest.main()
