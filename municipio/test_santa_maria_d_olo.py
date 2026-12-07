import unittest

from municipio.adapters.santa_maria_d_olo import SantaMariaDOloAyuntamientoAdapter, _notice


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
        self.visited = []

    def get(self, url, params, timeout):
        self.visited.append((url, dict(params)))
        if url.endswith("/edictes"):
            page = params["page"]
            if page == 0:
                return _Response({"totalEdictes": 2, "currentPage": 1, "edictes": [{"id_edicte": "abc", "titol": "Contractació de serveis", "data_publicacio": "2026-03-02"}]})
            return _Response({"totalEdictes": 2, "currentPage": 2, "edictes": [{"id_edicte": "def", "titol": "Aprovació d'ordenança", "data_publicacio": "2026-03-03"}]})
        ident = url.rsplit("/", 1)[-1]
        return _Response({"id_edicte": ident, "classificacions": [{"concepte": "Matèries", "categoria": "Contractació"}], "descripcio": "Avís públic", "documents": []})


class SantaMariaDOloTests(unittest.TestCase):
    def test_notice_keeps_non_urbanism_category_and_dates(self):
        notice = _notice({"id_edicte": "15", "titol": "Oferta d'ocupació", "data_publicacio": "2026-04-05", "data_retirada": "2026-04-20", "classificacions": [{"concepte": "Matèries", "categoria": "Personal"}]})
        self.assertEqual(notice["titulo"], "Oferta d'ocupació")
        self.assertIn("Personal", notice["categoria"])
        self.assertEqual(notice["fecha_publicacion"], "2026-04-05")
        self.assertEqual(notice["fecha_fin"], "2026-04-20")
        self.assertEqual(notice["id"], "etauler-825890004-15")

    def test_live_reader_walks_all_pages_and_retains_non_urbanism_notice(self):
        adapter = SantaMariaDOloAyuntamientoAdapter("santa-maria-d-olo")
        session = _Session()
        adapter._session_for_test = session
        # Replace requests.Session construction with the deterministic fixture.
        import unittest.mock
        with unittest.mock.patch("municipio.adapters.santa_maria_d_olo.requests.Session", return_value=session):
            result = adapter.read_anuncios("https://tauler.seu-e.cat/inici?idEns=825890004")
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(result.anuncios[0]["categoria"], "Matèries / Contractació")
        self.assertEqual(sum(1 for url, _ in session.visited if url.endswith("/edictes")), 2)


if __name__ == "__main__":
    unittest.main()
