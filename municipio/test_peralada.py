import unittest

from municipio.adapters.peralada import parse_notice_list, read_etauler


class _Response:
    def __init__(self, data):
        self.data = data

    def raise_for_status(self):
        return None

    def json(self):
        return self.data


class _Session:
    def __init__(self, pages):
        self.pages = pages
        self.list_calls = []

    def post(self, url, *, params, json, timeout):
        self.list_calls.append((json["state"], params["page"]))
        return _Response(self.pages[(json["state"], params["page"])])

    def get(self, url, *, params, timeout):
        edict_id = url.rsplit("/", 1)[-1]
        notice = next(n for page in self.pages.values() for n in page["edictes"] if n["id_edicte"] == edict_id)
        return _Response({
            "titol": notice["titol"], "descripcio": notice["descripcio"],
            "classificacions": notice["classificacions"], "data_publicacio": "03/02/2025",
            "data_retirada": None, "referencies": [], "documents": [], "adjunts": [],
        })


def _notice(identifier, title, classification):
    return {
        "id_edicte": f"1713280001_{identifier}", "titol": title, "descripcio": "Source description",
        "data_publicacio": "2025-02-03", "data_retirada": None,
        "tags": ["ACTIU"], "classificacions": [classification],
    }


def _page(notices, number, total_pages):
    return {"totalEdictes": len(notices), "edictes": notices, "currentPage": number, "totalPages": total_pages}


class PeraladaNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_keeps_original_category_and_stable_source_id(self):
        category = {"concepte": "Matèries", "categoria": "Recursos Humans", "subcategoria": "Plantilla i Relació llocs de treball", "tipus": 2}
        row = parse_notice_list(_page([_notice("42", "Convocatòria de plaça", category)], 0, 1), "1713280001", "1")[0]
        self.assertEqual(row["categoria"], [category])
        self.assertEqual(row["documento_id"], "1713280001_42")
        self.assertTrue(row["url"].startswith("https://tauler.seu-e.cat/detall?"))
        self.assertEqual(row["fecha_publicacion"], "2025-02-03")

    def test_reads_all_pages_of_active_and_historical_lists(self):
        hr = {"concepte": "Matèries", "categoria": "Recursos Humans"}
        urbanism = {"concepte": "Matèries", "categoria": "Urbanisme"}
        pages = {
            ("1", 0): _page([_notice("1", "Anunci de selecció", hr)], 0, 2),
            ("1", 1): _page([_notice("2", "Aprovació projecte", urbanism)], 1, 2),
            ("2", 0): _page([_notice("3", "Aprovació padró fiscal", {"concepte": "Matèries", "categoria": "Recursos Econòmics"})], 0, 1),
        }
        session = _Session(pages)
        result = read_etauler("https://tauler.seu-e.cat/inici?idEns=1713280001", session=session)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.clicks, 3)
        self.assertFalse(result.truncated)
        self.assertEqual(session.list_calls, [("1", 0), ("1", 1), ("2", 0)])
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {
            "1713280001_1", "1713280001_2", "1713280001_3",
        })


if __name__ == "__main__":
    unittest.main()
