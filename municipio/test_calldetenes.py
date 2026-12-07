import unittest

from municipio.adapters.calldetenes import _fetch_aoc, parse_archive_page, parse_etauler_record


class _Response:
    def __init__(self, value):
        self.value = value
        self.content = b""

    def raise_for_status(self):
        return None

    def json(self):
        return self.value


class _PagedSession:
    def __init__(self):
        self.calls = []

    def get(self, url, timeout=0):
        self.calls.append(url)
        page = int(url.split("page=", 1)[1].split("&", 1)[0])
        if page == 0:
            items = [self.record(f"803700000_{n}", f"Convocatòria municipal {n}") for n in range(10)]
        else:
            items = [self.record("803700000_10", "Aprovació del pressupost")]
        return _Response({"totalEdictes": 11, "edictes": items})

    @staticmethod
    def record(notice_id, title):
        return {
            "id_edicte": notice_id,
            "titol": title,
            "descripcio": "Anunci municipal",
            "data_publicacio": "2026-03-04",
            "data_retirada": "2026-03-25",
            "classificacions": [
                {"concepte": "Matèries", "categoria": "Recursos Econòmics", "subcategoria": None}
            ],
            "tags": ["ACTIU"],
        }


class CalldetenesAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        record = {
            "id_edicte": "803700000_42",
            "titol": "Convocatòria de ple municipal",
            "descripcio": "Sessió ordinària del ple.",
            "data_publicacio": "2026-02-01",
            "data_retirada": "2026-02-15",
            "classificacions": [{"concepte": "Tipus de Document", "categoria": "Publicació", "subcategoria": "Anunci"}],
            "tags": ["HISTORIC"],
        }
        parsed = parse_etauler_record(record)
        self.assertEqual(parsed["titulo"], "Convocatòria de ple municipal")
        self.assertEqual(parsed["fecha_publicacion"], "2026-02-01")
        self.assertEqual(parsed["fecha_fin"], "2026-02-15")
        self.assertEqual(parsed["categoria"]["Tipus de Document"], "Publicació / Anunci")
        self.assertEqual(parsed["clasificaciones_originales"], record["classificacions"])

    def test_aoc_api_visits_all_pages_and_deduplicates(self):
        session = _PagedSession()
        rows, pages, truncated = _fetch_aoc(session, "803700000", enrich=False)
        self.assertEqual(pages, 2)
        self.assertEqual(len(session.calls), 2)
        self.assertEqual(len(rows), 11)
        self.assertFalse(truncated)
        self.assertEqual(len({row["documento_id"] for row in rows}), 11)

    def test_municipal_archive_page_parses_published_entries(self):
        html = '''<html><body><main>
          <a href="/ajuntament/18-tauler-danuncis/compte-general.html">Compte General</a>
          <a href="/ajuntament/18-tauler-danuncis/?pag=2">2</a>
        </main></body></html>'''
        rows = parse_archive_page(html, "https://www.calldetenes.cat/ajuntament/18-tauler-danuncis/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Compte General")
        self.assertTrue(rows[0]["url"].endswith("/compte-general.html"))
        self.assertIsNone(rows[0]["fecha_publicacion"])


if __name__ == "__main__":
    unittest.main()
