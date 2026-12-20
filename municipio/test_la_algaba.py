"""Offline parser/adapter contract tests; no network or external fixtures."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import requests

from municipio.adapters.la_algaba import (
    SOURCE, SITUA_INVENTORY, SITUA_SEARCH, LaAlgabaAyuntamientoAdapter,
    parse_inventory, parse_situa_detail, parse_situa_page,
)
from municipio.manifest import load_manifest, load_yaml


def fixture(documents, extra=""):
    links = "".join(
        f'<tr><td><a href="https://laalgaba.sedelectronica.es/preview-document/'
        f'00000000-0000-0000-0000-{number:012d}">{title}</a></td></tr>'
        for number, title in documents
    )
    return ('<h2>7.1. PLANEAMIENTO URBANÍSTICO/PGOU</h2>'
            '<table class="TransparencyListPanel">' + links + '</table>' + extra)


DOCUMENTS = [
    (1, "NORMAS_URBANISTICAS"), (2, "Planos PGOU"), (3, "MEMORIA GENERAL"),
    (4, "Documento de Reformado de Modificacion Puntual del PGOU nº 3.Diligenciado"),
    (5, "Documento Reformado de Modificación Puntual nº 3 del PGOU"),
]


class LaAlgabaTests(unittest.TestCase):
    def test_groups_all_documents_by_instrument(self):
        rows = parse_inventory(fixture(DOCUMENTS + [DOCUMENTS[0]]))
        self.assertEqual(len(rows), 2)
        self.assertEqual([len(r["documentos"]) for r in rows], [3, 2])
        self.assertEqual(rows[1]["id"], "la-algaba-pgou-modificacion-3-reformado")
        for row in rows:
            self.assertEqual(row["codigo_ine"], "41007")
            self.assertEqual(row["provincia"], "Sevilla")
            self.assertEqual(row["inventory_url"], SOURCE)
            for field in ("fecha", "fecha_publicacion", "fecha_acuerdo", "fecha_aprob", "lat", "lon", "fase"):
                self.assertNotIn(field, row)
            self.assertFalse(row["publication_ready"])

    def test_distinct_modification_is_not_folded_into_number_three(self):
        rows = parse_inventory(fixture(DOCUMENTS + [(6, "Documento Reformado de Modificación Puntual nº 4 del PGOU")]))
        self.assertEqual(len(rows), 3)
        self.assertEqual(len(rows[-1]["documentos"]), 1)

    def test_plain_modification_report_is_not_the_reformado(self):
        title = "Documento Modificacion Puntual 3 PGOU.report"
        rows = parse_inventory(fixture(DOCUMENTS + [(8, title)]))
        self.assertEqual([row["id"] for row in rows], [
            "la-algaba-pgou",
            "la-algaba-pgou-modificacion-3-reformado",
            "la-algaba-pgou-modificacion-3",
        ])
        plain = rows[-1]
        self.assertEqual(plain["titulo"], "Modificación Puntual n.º 3 del PGOU de La Algaba")
        self.assertEqual(plain["tipo"], "modificacion_planeamiento")
        self.assertEqual(plain["documentos"], [{
            "titulo": title,
            "url": "https://laalgaba.sedelectronica.es/preview-document/00000000-0000-0000-0000-000000000008",
            "inventory_url": SOURCE,
        }])
        self.assertEqual(len(rows[1]["documentos"]), 2)

    def test_reject_empty_wrong_folder_and_login(self):
        for html in (fixture([]), "<h1>Identifícate</h1>", fixture(DOCUMENTS).replace("/PGOU", "/OTRA")):
            with self.subTest(html=html[:50]), self.assertRaises(ValueError):
                parse_inventory(html)

    def test_never_silently_truncates_pagination(self):
        for control in ('<button>Mostrar más</button>', '<a rel="next">2</a>', '<input value="Siguiente">'):
            with self.subTest(control=control), self.assertRaises(ValueError):
                parse_inventory(fixture(DOCUMENTS, control))

    def test_unsupported_documents_require_review(self):
        for title in ("Solicitud licencia obras", "Licitación redacción PGOM", "Noticias", "ESTUDIO DE DETALLE"):
            with self.subTest(title=title), self.assertRaises(ValueError):
                parse_inventory(fixture(DOCUMENTS + [(7, title)]))
        with self.assertRaises(ValueError):
            parse_inventory(fixture(DOCUMENTS).replace("https://laalgaba.sedelectronica.es/preview-document/", "https://example.org/preview-document/"))

    def test_adapter_live_response_contract_and_atomic_failure(self):
        adapter = LaAlgabaAyuntamientoAdapter("la-algaba")
        response = Mock(url=SOURCE, text=fixture(DOCUMENTS))
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "proyectos.jsonl"
            with patch("municipio.adapters.la_algaba.requests.get", return_value=response):
                result = adapter.backfill_proyectos(output)
                self.assertEqual(result["count"], 2)
                self.assertEqual(result["documents"], 5)
                previous = output.read_text()
                self.assertEqual(len([json.loads(line) for line in previous.splitlines()]), 2)
                response.text = fixture(DOCUMENTS, "<button>Mostrar más</button>")
                with self.assertRaises(ValueError):
                    adapter.update_proyectos(output, Path(folder) / "state.json")
                self.assertEqual(output.read_text(), previous)
                response.text = fixture(DOCUMENTS)
                response.url = "https://example.org/"
                with self.assertRaises(ValueError):
                    adapter.backfill_proyectos(output)
            licences = Path(folder) / "licencias.jsonl"
            self.assertTrue(adapter.backfill_licencias(licences)["disabled"])
            self.assertEqual(licences.read_text(), "")

    def test_situa_page_rejects_another_municipality(self):
        payload = {
            "iTotalDisplayRecords": 1,
            "aaData": [[
                "CÓRDOBA", "SANTAELLA", "PGOU", "03/07/09", "LOUA",
                "", "<a class='docuPlan' name=25760 href='#'></a>", "",
            ]],
        }
        with self.assertRaises(ValueError):
            parse_situa_page(payload)

    def test_situa_detail_keeps_published_documents(self):
        instrument = {
            "source_id": "25760", "figura": "PGOU",
            "fecha_aprob": "2009-07-03", "conforme_a": "LOUA",
        }
        row = parse_situa_detail(_situa_detail(), instrument)
        self.assertEqual(row["id"], "la-algaba-situa-25760")
        self.assertEqual(row["codigo_ine"], "41007")
        self.assertEqual(row["fecha_aprob"], "2009-07-03")
        self.assertEqual(row["documentos"], [{
            "titulo": "Normas urbanísticas",
            "url": "https://ws132.juntadeandalucia.es/situadifusion/pages/descargaDocumentos.jsf?doc=3748",
            "grupos_fuente": ["44789DocumentosTécnicos"],
        }])
        self.assertFalse(row["publication_ready"])
        self.assertEqual(row["geometry_status"], "unavailable")

    def test_sede_timeout_reads_situa_and_http_error_does_not(self):
        adapter = LaAlgabaAyuntamientoAdapter("la-algaba")
        responses = [
            _Response(_SEARCH_HTML, SITUA_SEARCH),
            _Response(_RESULT_HTML, "https://ws132.juntadeandalucia.es/situadifusion/pages/result.jsf"),
            _Response("", SITUA_INVENTORY, payload={
                "iTotalDisplayRecords": 1,
                "aaData": [[
                    "SEVILLA", "ALGABA, LA", "PGOU", "03/07/09", "LOUA",
                    "", "<a class='docuPlan' name=25760 href='#'></a>", "",
                ]],
            }),
            _Response(_situa_detail(), "https://ws132.juntadeandalucia.es/situadifusion/pages/result.jsf"),
        ]
        session = Mock()
        session.headers = {}
        session.request.side_effect = responses
        session.__enter__ = Mock(return_value=session)
        session.__exit__ = Mock(return_value=False)
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "proyectos.jsonl"
            with patch("municipio.adapters.la_algaba.requests.get", side_effect=requests.ConnectTimeout("handshake")), \
                    patch("municipio.adapters.la_algaba.requests.Session", return_value=session):
                result = adapter.backfill_proyectos(output)
            self.assertEqual(result["coverage"], "situa_planes_aprobados")
            self.assertEqual(result["count"], 1)
            self.assertEqual(result["documents"], 1)
            written = json.loads(output.read_text())
            self.assertEqual(written["source"], "junta_de_andalucia")

            http = Mock(url=SOURCE, text="denied")
            http.raise_for_status.side_effect = requests.HTTPError("403")
            with patch("municipio.adapters.la_algaba.requests.get", return_value=http), \
                    patch("municipio.adapters.la_algaba.requests.Session") as situa:
                with self.assertRaises(requests.HTTPError):
                    adapter.backfill_proyectos(output)
                situa.assert_not_called()

    def test_manifest(self):
        manifest = load_manifest("la-algaba")
        raw = load_yaml(manifest.path)
        self.assertEqual(raw["codigo_ine"], "41007")
        self.assertEqual(manifest.provincia, "Sevilla")
        self.assertFalse(manifest.licencias.enabled)
        self.assertTrue(raw["schedule"]["enabled"])
        self.assertFalse(raw["geocode"]["jitter_missing"])
        self.assertEqual(manifest.portal.adapter, "municipio.adapters.la_algaba:LaAlgabaAyuntamientoAdapter")


_SEARCH_HTML = """
<form action="/situadifusion/pages/search.jsf">
<input type="hidden" name="javax.faces.ViewState" value="v1">
<a id="formulariomapa:commandRedirige"></a>
</form>
"""
_RESULT_HTML = """
<form action="/situadifusion/pages/result.jsf">
<input type="hidden" name="javax.faces.ViewState" value="v2">
<input type="hidden" name="codigosMunicipios" value="41007">
<input type="hidden" name="codFigura" value="">
<a id="j_id6:tipoPlaneamiento"></a>
</form>
"""


def _situa_detail():
    return """
<input type="hidden" name="codFigura" value="25760">
<table>
<tr><td><span class="area-filter-label">Figura:</span></td><td>PGOU - Plan General de Ordenación Urbanística</td></tr>
<tr><td><span class="area-filter-label">Ámbito Territorial:</span></td><td>MUNICIPAL - Municipal ALGABA, LA</td></tr>
<tr><td><span class="area-filter-label">Fecha de Aprobación:</span></td><td>03/07/09</td></tr>
<tr><td><span class="area-filter-label">Estado:</span></td><td>Vigente</td></tr>
<tr><td><span class="area-filter-label">Objeto:</span></td><td>2009</td></tr>
</table>
<script>var mapa = [{"nombre": "Normas urbanísticas", "enlace": "<a class='descargaDoc' href='descargaDocumentos.jsf?doc=3748'></a>", "clave": "44789DocumentosTécnicos"}];</script>
"""


class _Response:
    def __init__(self, text, url, payload=None):
        self.text = text
        self.url = url
        self._payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload


if __name__ == "__main__":
    unittest.main()
