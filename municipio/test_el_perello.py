import json
import unittest
from pathlib import Path

from municipio.adapters.el_perello import ElPerelloAyuntamientoAdapter, parse_notice


class Response:
    def __init__(self, value, text=None):
        self.value = value
        self.text = text if text is not None else json.dumps(value)

    def raise_for_status(self):
        return None

    def json(self):
        return self.value


class FakeSession:
    def __init__(self):
        self.pages = []

    def post(self, url, json, **kwargs):
        page = int(url.split("page=", 1)[1].split("&", 1)[0])
        self.pages.append(page)
        rows = [
            [{"id_edicte": "101", "titol": "Borsa de treball d'administratiu",
              "descripcio": "Bases de la convocatòria", "data_publicacio": "2026-11-02",
              "data_retirada": "2026-11-20", "tags": ["ACTIU"],
              "classificacions": [{"concepte": "Tipus de documents", "categoria": "Publicació",
                                   "subcategoria": "Anunci"}]}],
            [{"id_edicte": "102", "titol": "Aprovació inicial del POUM",
              "data_publicacio": "2026-10-12", "tags": ["HISTORIC"],
              "classificacions": [{"concepte": "Urbanisme", "categoria": "Planejament"}]}],
        ][page]
        return Response({"edictes": rows, "totalEdictes": 2, "totalPages": 2, "currentPage": page})

    def get(self, url, **kwargs):
        if "/evidencia?" in url:
            return Response({}, '<Evidencia><Parametre nom="EXPEDIENT">EXP-2026/4</Parametre>'
                                '<Parametre nom="FITXER">bases.pdf</Parametre></Evidencia>')
        notice_id = url.split("/edictes/", 1)[1].split("?", 1)[0]
        return Response({"id_edicte": notice_id,
                         "classificacions": [], "documents": [], "adjunts": []})


class ElPerelloTests(unittest.TestCase):
    def test_notice_metadata_and_original_non_urbanism_category(self):
        item = {"id_edicte": "101", "titol": "Borsa de treball",
                "data_publicacio": "2026-11-02", "data_retirada": "2026-11-20",
                "classificacions": [{"concepte": "Publicació", "categoria": "Recursos humans",
                                     "subcategoria": "Selecció"}]}
        row = parse_notice(item, {"descripcio": "Bases", "documents": [
            {"uuidDocument": "doc-uuid"}]}, '<Evidencia><Parametre nom="EXPEDIENT">2026/4</Parametre>'
            '<Parametre nom="FITXER">bases.pdf</Parametre></Evidencia>')
        self.assertEqual(row["fecha_publicacion"], "2026-11-02")
        self.assertEqual(row["url"], "https://tauler.seu-e.cat/detall?idEns=4310420002&idEdicte=101")
        self.assertEqual(row["categoria"], "Recursos humans")
        self.assertEqual(row["expediente"], "2026/4")
        self.assertEqual(row["archivo"], "bases.pdf")
        self.assertIn("/documents/doc-uuid/info?ens=4310420002", row["adjuntos"][0]["url"])

    def test_reads_all_pages_and_does_not_filter_non_urbanism_records(self):
        session = FakeSession()
        adapter = ElPerelloAyuntamientoAdapter("el-perello", {"session": session})
        result = adapter.read_anuncios("https://tauler.seu-e.cat/inici?idEns=4310420002")
        self.assertEqual(session.pages, [0, 1])
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["titulo"], "Borsa de treball d'administratiu")


if __name__ == "__main__":
    unittest.main()
