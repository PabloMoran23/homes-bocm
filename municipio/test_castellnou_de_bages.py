from __future__ import annotations

import unittest

from municipio.adapters.castellnou_de_bages import parse_edict, read_etauler


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload
        self.content = payload.encode() if isinstance(payload, str) else b""

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class FakeSession:
    def __init__(self):
        self.calls = []

    def get(self, url, *, params=None, headers, timeout):
        params = dict(params or {})
        self.calls.append((url, params))
        if url.endswith("/rss?ens=806200000&locale=ca&page=1"):
            return FakeResponse('<?xml version="1.0"?><rss xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/"><channel><opensearch:totalResults>0</opensearch:totalResults><opensearch:itemsPerPage>100</opensearch:itemsPerPage><opensearch:startIndex>1</opensearch:startIndex></channel></rss>')
        if url.endswith("/edictes"):
            page = params["page"]
            rows = {
                0: [{"id_edicte": "100", "titol": "Convocatòria operari de brigada",
                     "data_publicacio": "2026-02-01", "data_retirada": "2026-02-10",
                     "classificacions": [{"concepte": "Matèries", "categoria": "Recursos Humans"}]}],
                1: [{"id_edicte": "101", "titol": "Aprovació inicial planejament",
                     "data_publicacio": "2026-02-11", "tags": ["ACTIU"]}],
            }[page]
            return FakeResponse({"totalEdictes": 2, "totalPages": 2,
                                 "currentPage": page, "edictes": rows})
        edict_id = url.rsplit("/", 1)[-1]
        if edict_id == "100":
            return FakeResponse({"id_edicte": "100", "titol": "Convocatòria operari de brigada",
                                 "data_publicacio": "01/02/2026", "data_retirada": "10/02/2026",
                                 "descripcio": "Borsa de treball", "classificacions": [
                                     {"concepte": "Matèries", "categoria": "Recursos Humans"},
                                     {"concepte": "Tipus de documents", "categoria": "Publicació",
                                      "subcategoria": "Anunci"}],
                                 "documents": [{"uuidEdicte": "doc-100"}]})
        return FakeResponse({"id_edicte": "101", "titol": "Aprovació inicial planejament",
                             "data_publicacio": "11/02/2026", "classificacions": [
                                 {"concepte": "Matèries", "categoria": "Urbanisme"}]})


class CastellnouDeBagesNoticeTests(unittest.TestCase):
    def test_reads_all_pages_and_retains_non_urbanism_notice(self):
        session = FakeSession()
        result = read_etauler(session=session)

        self.assertEqual(result.clicks, 3)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        job = result.anuncios[0]
        self.assertEqual(job["categoria"], "Recursos Humans")
        self.assertEqual(job["procedimiento"], "Publicació / Anunci")
        self.assertEqual(job["fecha_publicacion"], "2026-02-01")
        self.assertEqual(job["fecha_fin"], "2026-02-10")
        self.assertEqual(job["expediente"], None)
        self.assertEqual(job["adjuntos"][0]["url"],
                         "https://tauler.seu-e.cat/api/documents/doc-100/info?ens=806200000")
        self.assertEqual(result.anuncios[1]["categoria"], "Urbanisme")
        self.assertEqual([call[1]["page"] for call in session.calls if call[0].endswith("/edictes")], [0, 1])

    def test_parse_edict_preserves_original_classifications(self):
        record = parse_edict({"id_edicte": "7", "titol": "Avís", "data_publicacio": "2026-04-03",
                              "classificacions": [{"concepte": "Matèries", "categoria": "Govern"}]})
        self.assertEqual(record["id"], "etauler-806200000-7")
        self.assertEqual(record["fecha_publicacion"], "2026-04-03")
        self.assertIsNone(record["fecha_fin"])
        self.assertEqual(record["clasificaciones"][0]["categoria"], "Govern")


if __name__ == "__main__":
    unittest.main()
