import unittest

from municipio.adapters.gurb import parse_notice, parse_planning, read_board


class _Response:
    def __init__(self, value):
        self.value = value

    def raise_for_status(self):
        return None

    def json(self):
        return self.value


class _Session:
    def __init__(self):
        self.headers = {}
        self.calls = []

    def post(self, url, json, timeout):
        self.calls.append((url, json["state"]))
        from urllib.parse import parse_qs, urlparse
        page = int(parse_qs(urlparse(url).query)["page"][0])
        state = json["state"]
        data = {
            ("1", 0): [{"id_edicte": "100", "titol": "Anunci de selecció de personal", "descripcio": "Bases de la convocatòria", "data_publicacio": "2026-02-03", "classificacions": [{"concepte": "Matèries", "categoria": "Recursos Humans"}]}],
            ("1", 1): [{"id_edicte": "101", "titol": "Aprovació inicial pressupost", "data_publicacio": "2026-02-04"}],
            ("2", 0): [{"id_edicte": "99", "titol": "Aviso archivado", "data_publicacio": "2025-12-01"}],
        }
        total = 2 if state == "1" else 1
        return _Response({"totalEdictes": total, "edictes": data.get((state, page), [])})

    def get(self, url, timeout):
        notice_id = url.split("/edictes/")[1].split("?")[0]
        return _Response({"id_edicte": notice_id, "titol": {"100": "Anunci de selecció de personal", "101": "Aprovació inicial pressupost", "99": "Aviso archivado"}[notice_id], "data_publicacio": "03/02/2026", "classificacions": [], "documents": [], "adjunts": []})


class GurbAdapterTests(unittest.TestCase):
    def test_notice_keeps_non_urbanism_notice_and_original_category(self):
        row = parse_notice({"id_edicte": "42", "titol": "Convocatòria de plaça", "data_publicacio": "2026-01-15", "classificacions": [{"categoria": "Recursos Humans"}]})
        self.assertIn("Convocatòria", row["titulo"])
        self.assertEqual("2026-01-15", row["fecha_publicacion"])
        self.assertEqual("Recursos Humans", row["categoria"][0]["categoria"])
        self.assertEqual("https://tauler.seu-e.cat/detall?idEns=810000000&idEdicte=42", row["url"])

    def test_reads_all_pages_and_both_current_and_archive_states(self):
        session = _Session()
        result = read_board(session=session, page_size=1)
        self.assertFalse(result.truncated)
        self.assertEqual(3, len(result.anuncios))
        self.assertEqual(3, result.clicks)
        self.assertEqual({"100", "101", "99"}, {row["documento_id"] for row in result.anuncios})
        self.assertEqual(2, sum(1 for _, state in session.calls if state == "1"))
        self.assertEqual(1, sum(1 for _, state in session.calls if state == "2"))

    def test_planning_inventory_has_verified_links(self):
        html = '''<div><a href="/ajuntament/normativa/urbanisme/planejament-urbanistic-en-tramit/pla.html">Modificació puntual de les NNSS</a><p>15/04/2026</p></div>'''
        rows = parse_planning(html)
        self.assertEqual(1, len(rows))
        self.assertEqual("2026-04-15", rows[0]["fecha_publicacion"])


if __name__ == "__main__":
    unittest.main()
