import unittest

from municipio.adapters.serinya import (
    ENS,
    SerinyaAyuntamientoAdapter,
    parse_cido_page,
    parse_cido_detail,
    parse_notice_page,
    parse_planning_inventory,
)


class _Response:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class _Session:
    def __init__(self, *args, **kwargs):
        self.headers = {}
        self.pages = {
            0: {"totalPages": 2, "currentPage": 0, "edictes": [{
                "id_edicte": "1719030008_1", "titol": "Convocatòria de personal",
                "descripcio": "Bases del procés", "data_publicacio": "2025-02-03",
                "data_retirada": "2025-03-03", "tags": ["ACTIU"],
                "classificacions": [{"concepte": "Matèries", "categoria": "Personal"}],
            }]},
            1: {"totalPages": 2, "currentPage": 1, "edictes": [{
                "id_edicte": "1719030008_2", "titol": "Aprovació inicial del POUM",
                "data_publicacio": "04/02/2025", "tags": ["HISTORIC"],
                "classificacions": [{"concepte": "Matèries", "categoria": "Urbanisme"}],
            }]},
        }

    def close(self):
        return None

    def get(self, url, params=None, timeout=None):
        if url.endswith("datastore_search"):
            return _Response({"success": True, "result": {"records": [], "total": 0}})
        if url.endswith("/edictes"):
            return _Response(self.pages[params["page"]])
        if "/evidencia" in url:
            response = _Response({})
            response.text = "<Evidencia><Parametre nom='EXPEDIENT'>X2025/1</Parametre></Evidencia>"
            return response
        if "/edictes/" in url:
            return _Response({"descripcio": "Detalle publicado", "classificacions": [],
                              "documents": [], "adjunts": []})
        raise AssertionError(url)


class SerinyaAdapterTests(unittest.TestCase):
    def test_notice_parser_preserves_non_urbanism_and_explicit_dates(self):
        records, pages, current = parse_notice_page({
            "totalPages": 1, "currentPage": 0, "edictes": [{
                "id_edicte": "1719030008_5", "titol": "Bases de convocatòria laboral",
                "data_publicacio": "2025-01-02", "data_retirada": None,
                "classificacions": [{"categoria": "Personal"}], "tags": ["ACTIU"],
            }],
        })
        self.assertEqual((pages, current), (1, 0))
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["fecha_publicacion"], "2025-01-02")
        self.assertIsNone(records[0]["fecha_fin"])
        self.assertEqual(records[0]["categoria"][0]["categoria"], "Personal")

    def test_reader_visits_all_pages_and_unions_all_subjects(self):
        import municipio.adapters.serinya as module
        old_session = module.requests.Session
        module.requests.Session = _Session
        try:
            result = SerinyaAyuntamientoAdapter("serinya").read_anuncios(
                "https://tauler.seu-e.cat/inici?idEns=" + ENS
            )
        finally:
            module.requests.Session = old_session
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], [
            "Convocatòria de personal", "Aprovació inicial del POUM"
        ])
        self.assertEqual(result.anuncios[0]["expediente"], "X2025/1")

    def test_planning_inventory_parser(self):
        html = """<table><tr><th>Normativa</th><th>Data de publicació</th><th>Enllaç</th><th>Documents</th><th>Més informació</th></tr>
        <tr><td>Modificació urbanística</td><td>10-03-2024</td><td></td><td><a href='/doc.pdf'>Acord</a></td><td>Informació</td></tr></table>"""
        rows = parse_planning_inventory(html, "https://seu-e.cat/inventory")
        self.assertEqual(rows[0]["fecha_publicacion"], "2024-03-10")
        self.assertEqual(rows[0]["documentos"][0]["url"], "https://seu-e.cat/doc.pdf")

    def test_cido_source_records_keep_provenance_and_dates(self):
        rows, total = parse_cido_page({"success": True, "result": {"total": 1, "records": [{
            "_id": 8001, "CODI_ENS": ENS, "RESUM": "Una plaça de peó",
            "DATA_PUB": "2025-03-04T00:00:00", "DATA_DARRER_ANUNCI": "2025-03-05T00:00:00",
            "TERMINI_PRESENTACIO": "2025-03-15T00:00:00", "ENLLAÇ": "https://cido.diba.cat/oposicions/123",
        }]}})
        self.assertEqual(total, 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-03-04")
        self.assertEqual(rows[0]["fecha_limite_presentacion"], "2025-03-15")
        self.assertEqual(rows[0]["url_fuente"].split("/")[2], "seu-e.cat")

    def test_cido_detail_parser_keeps_procedure_expediente_and_documents(self):
        html = """<h1>Convocatòria</h1><p>Expedient X2026/0134</p>
        <p>Sistema de selecció Concurs de mèrits Tipus de personal Laboral temporal</p>
        <p>Matèries Obres / Manteniment Torn reservat Brigada jove</p>
        <a href='/files/bases.pdf'>Bases específiques</a>"""
        result = parse_cido_detail(html, "https://cido.diba.cat/oposicions/1")
        self.assertEqual(result["expediente"], "X2026/0134")
        self.assertEqual(result["procedimiento"], "Concurs de mèrits")
        self.assertEqual(result["categoria_original"], "Obres / Manteniment")
        self.assertEqual(result["adjuntos"][0]["url"], "https://cido.diba.cat/files/bases.pdf")


if __name__ == "__main__":
    unittest.main()
