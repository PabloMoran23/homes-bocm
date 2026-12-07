import unittest

from municipio.adapters.bellpuig import _read_feed, parse_listing


class _Response:
    def __init__(self, payload):
        self.payload = payload
        self.url = "https://tauler.seu-e.cat/api/edictes"

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class _Session:
    def __init__(self, payloads):
        self.payloads = payloads
        self.calls = []

    def get(self, url, params=None, **kwargs):
        self.calls.append((url, params))
        page = params["page"]
        return _Response(self.payloads[page])


def _notice(identifier, title, category):
    return {
        "id_edicte": identifier,
        "titol": title,
        "descripcio": title + " - publicat pel tauler",
        "data_publicacio": "2026-03-04",
        "data_retirada": "2026-03-18",
        "tags": ["ACTIU"],
        "classificacions": [{"concepte": "Matèries", "categoria": category, "subcategoria": None, "tipus": 2}],
    }


class BellpuigNoticeTests(unittest.TestCase):
    def test_listing_preserves_non_urbanism_notice_and_original_category(self):
        rows = parse_listing({"edictes": [_notice("781", "Aprovació inicial del pressupost municipal", "Recursos Econòmics")]}, "2505010007", 0)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Aprovació inicial del pressupost municipal")
        self.assertEqual(rows[0]["categoria"], "Recursos Econòmics")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-04")
        self.assertEqual(rows[0]["fecha_fin"], "2026-03-18")
        self.assertEqual(rows[0]["id"], "aoc-etaule-2505010007-781")

    def test_reads_every_page_without_filtering(self):
        payloads = {
            0: {"totalEdictes": 2, "edictes": [_notice("1", "Convocatòria laboral", "Recursos Humans")]},
            1: {"totalEdictes": 2, "edictes": [_notice("2", "Aprovació POUM", "Urbanisme")]},
        }
        session = _Session(payloads)
        rows, pages, truncated = _read_feed(session, "2505010007", page_size=1, detail=False, pause=lambda _s: None)
        self.assertEqual(pages, 2)
        self.assertFalse(truncated)
        self.assertEqual([row["documento_id"] for row in rows], ["1", "2"])
        self.assertEqual([params["page"] for _, params in session.calls], [0, 1])
        self.assertEqual(rows[0]["categoria"], "Recursos Humans")


if __name__ == "__main__":
    unittest.main()
