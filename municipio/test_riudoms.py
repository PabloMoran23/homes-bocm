import unittest
from unittest.mock import patch

from municipio.adapters.riudoms import RiudomsAyuntamientoAdapter


class _Response:
    def __init__(self, data):
        self.data = data
        self.headers = {"Content-Type": "application/json"}
        self.text = "{}"

    def raise_for_status(self):
        return None

    def json(self):
        return self.data


class _Session:
    def __init__(self):
        self.headers = {}
        self.verify = True
        self.calls = []

    def get(self, url, params=None, timeout=None):
        self.calls.append((url, params))
        if url.endswith("/edictes"):
            page = params["page"]
            record = {
                "id_edicte": str(100 + page),
                "titol": "Borsa de treball de socorrista" if page == 0 else "Aprovació inicial del pressupost municipal",
                "descripcio": "Convocatòria pública" if page == 0 else "Exposició pública del pressupost",
                "data_publicacio": "2026-03-02" if page == 0 else "2026-03-03",
                "data_retirada": "2026-03-20",
                "tags": ["ACTIU"] if page == 0 else ["HISTORIC"],
                "classificacions": [],
            }
            return _Response({"totalPages": 2, "currentPage": page, "totalEdictes": 2, "edictes": [record]})
        doc_id = url.rsplit("/", 1)[-1]
        if url.endswith("/evidencia"):
            response = _Response({})
            response.headers = {"Content-Type": "application/xml"}
            response.text = "<Evidencia />"
            return response
        category = "Recursos Humans" if doc_id == "100" else "Hisenda"
        procedure = "Selecció de personal" if doc_id == "100" else "Pressupostos"
        return _Response({
            "id_edicte": doc_id,
            "titol": "Borsa de treball de socorrista" if doc_id == "100" else "Aprovació inicial del pressupost municipal",
            "descripcio": "Text original del tauler",
            "classificacions": [{"concepte": "Matèries", "categoria": category, "subcategoria": procedure}],
            "documents": [],
            "adjunts": [],
        })


class RiudomsAdapterTests(unittest.TestCase):
    def test_reads_all_pages_and_non_urbanism_notice(self):
        session = _Session()
        with patch("municipio.adapters.riudoms.requests.Session", return_value=session):
            result = RiudomsAyuntamientoAdapter("riudoms", {}).read_anuncios(
                "https://tauler.seu-e.cat/inici?idEns=4312990004"
            )

        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        employment = next(row for row in result.anuncios if row["documento_id"] == "100")
        self.assertEqual(employment["categoria"], "Recursos Humans")
        self.assertEqual(employment["procedimiento"], "Selecció de personal")
        self.assertEqual(employment["fecha_publicacion"], "2026-03-02")
        self.assertEqual(employment["id"], "aoc-etauler-4312990004-100")
        self.assertEqual(session.calls[0][1]["page"], 0)
        self.assertEqual(session.calls[1][1]["page"], 1)

    def test_archive_rows_are_not_filtered_by_subject_or_state(self):
        session = _Session()
        with patch("municipio.adapters.riudoms.requests.Session", return_value=session):
            result = RiudomsAyuntamientoAdapter("riudoms", {}).read_anuncios(
                "https://tauler.seu-e.cat/inici?idEns=4312990004"
            )
        archive = next(row for row in result.anuncios if row["documento_id"] == "101")
        self.assertEqual(archive["estado"], ["HISTORIC"])
        self.assertEqual(archive["categoria"], "Hisenda")

    def test_planning_inventory_parser_preserves_explicit_date_and_documents(self):
        markup = '''<div><h1>Planejament urbanístic general</h1><div class="field-name-body">
        <table><tr><td><p>Modificació puntual núm. 36 de Riudoms</p></td></tr>
        <tr><td><a href="/files/plan.pdf">Document del pla</a></td></tr>
        <tr><td><a href="/files/dogc.pdf">Publicació al DOGC núm. 9776 de 20.10.26</a></td></tr></table>
        </div></div>'''
        rows = RiudomsAyuntamientoAdapter.parse_planning(
            markup, "https://www.riudoms.cat/planejament-urbanistic-general", "planeamiento_urbanistico_general"
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-10-20")
        self.assertEqual(rows[0]["documentos"][0]["url"], "https://www.riudoms.cat/files/plan.pdf")


if __name__ == "__main__":
    unittest.main()
