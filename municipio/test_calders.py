import unittest

from municipio.adapters.calders import CaldersAyuntamientoAdapter, parse_etauler_page


class _Response:
    def __init__(self, value):
        self.value = value

    def raise_for_status(self):
        pass

    def json(self):
        return self.value


class _Session:
    def __init__(self):
        self.headers = {}
        self.urls = []

    def get(self, url, timeout):
        self.urls.append(url)
        if "/api/edictes?" in url:
            page = int(url.split("page=")[1].split("&")[0])
            if page == 0:
                return _Response({"totalEdictes": 2, "edictes": [{
                    "id_edicte": "9001", "titol": "Convocatòria de plaça d'administratiu",
                    "descripcio": "Selecció de personal", "data_publicacio": "2026-03-04",
                    "data_retirada": "2026-03-20", "tags": ["ACTIU"],
                    "classificacions": [{"concepte": "Matèries", "categoria": "Recursos Humans",
                                         "subcategoria": "Dotació de personal"}],
                }]})
            return _Response({"totalEdictes": 2, "edictes": [{
                "id_edicte": "9002", "titol": "Aprovació d'ordenança fiscal",
                "descripcio": "Informació pública", "data_publicacio": "12/03/2026",
                "data_retirada": None, "tags": ["HISTORIC"],
                "classificacions": [{"concepte": "Matèries", "categoria": "Ordenances i reglaments"}],
            }]})
        return _Response({"titol": "", "descripcio": "", "classificacions": [],
                          "documents": [], "adjunts": [], "data_publicacio": "12/03/2026"})


class CaldersAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_and_original_category(self):
        rows = parse_etauler_page({"edictes": [{
            "id_edicte": "42", "titol": "Convocatòria de plaça d'administratiu",
            "descripcio": "Procés selectiu municipal", "data_publicacio": "2026-04-02",
            "data_retirada": "2026-04-20", "tags": ["ACTIU"],
            "classificacions": [{"concepte": "Matèries", "categoria": "Recursos Humans",
                                 "subcategoria": "Dotació de personal"}],
        }]})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "etauler-calders-42")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-04-02")
        self.assertIn("Recursos Humans", rows[0]["categoria"])
        self.assertNotIn("urban", rows[0]["titulo"].lower())

    def test_reads_all_api_pages_without_subject_filter(self):
        adapter = CaldersAyuntamientoAdapter("calders")
        adapter.session = _Session()
        rows, pages, truncated = adapter._etauler_anuncios()
        self.assertEqual(pages, 2)
        self.assertFalse(truncated)
        self.assertEqual([row["documento_id"] for row in rows], ["9001", "9002"])
        self.assertTrue(any("page=1" in url for url in adapter.session.urls))
        self.assertTrue(any("page=0" in url for url in adapter.session.urls))
        self.assertTrue(any("api/edictes/9001" in url for url in adapter.session.urls))

    def test_poum_requires_official_pdf_link(self):
        html = '''<html><h1>Plans d'ordenació urbanística municipal - POUM</h1>
        <p>Planejament vigent.</p><a href="/media/repository/plans_i_campanyes/POUM/POUM.pdf">Descarregar</a></html>'''
        row = CaldersAyuntamientoAdapter.parse_poum(html)[0]
        self.assertEqual(row["url_documento"], "https://www.calders.cat/media/repository/plans_i_campanyes/POUM/POUM.pdf")
        self.assertIsNone(row["geometry"])


if __name__ == "__main__":
    unittest.main()
