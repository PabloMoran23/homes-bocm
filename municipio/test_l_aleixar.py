import unittest

from municipio.adapters.l_aleixar import LAleixarAyuntamientoAdapter


class _Response:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class LAleixarAdapterTests(unittest.TestCase):
    def test_reads_all_pages_and_preserves_non_urbanism_notice(self):
        requested = []

        def post(url, *, json, timeout):
            requested.append((url, json["state"]))
            state = json["state"]
            page = int(url.split("page=")[1].split("&")[0])
            if state == "0":
                notices = [
                    {"id_edicte": "emp-1", "titol": "Borsa de treball", "descripcio": "Bases de selecció", "data_publicacio": "2026-04-02", "data_retirada": "2026-04-20", "tags": ["ACTIU"], "classificacions": [{"categoria": "Personal", "subcategoria": "Selecció"}]},
                    {"id_edicte": "urb-2", "titol": "Aprovació inicial del planejament", "descripcio": "", "data_publicacio": "2026-03-01", "data_retirada": None, "tags": ["HISTORIC"], "classificacions": []},
                ]
                pages = [notices[:1], notices[1:]]
            else:
                pages = [[{"id_edicte": "emp-1", "titol": "Borsa de treball", "descripcio": "Bases de selecció", "data_publicacio": "2026-04-02", "data_retirada": "2026-04-20", "tags": ["ACTIU"], "classificacions": []}]]
            selected = pages[page] if page < len(pages) else []
            return _Response({"totalEdictes": 2 if state == "0" else 1, "edictes": selected})

        adapter = LAleixarAyuntamientoAdapter("l-aleixar", {"request_post": post, "page_size": 1})
        result = adapter.read_anuncios("https://tauler.seu-e.cat/inici?idEns=4300750006")
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 3)
        self.assertEqual(len(result.anuncios), 2)
        employment = next(row for row in result.anuncios if row["documento_id"] == "emp-1")
        self.assertEqual(employment["titulo"], "Borsa de treball")
        self.assertEqual(employment["fecha_publicacion"], "2026-04-02")
        self.assertEqual(employment["categoria"], "Personal")
        self.assertTrue(employment["url"].startswith("https://"))
        self.assertEqual(len(requested), 3)

    def test_page_failure_is_not_reported_as_complete(self):
        calls = 0

        def post(url, *, json, timeout):
            nonlocal calls
            calls += 1
            if calls == 1:
                return _Response({"totalEdictes": 2, "edictes": [{"id_edicte": "1", "titol": "Avis", "classificacions": []}]})
            raise OSError("temporary failure")

        adapter = LAleixarAyuntamientoAdapter("l-aleixar", {"request_post": post, "page_size": 1})
        result = adapter.read_anuncios("https://tauler.seu-e.cat/inici?idEns=4300750006")
        self.assertTrue(result.truncated)
        self.assertEqual(len(result.anuncios), 1)


if __name__ == "__main__":
    unittest.main()
