import unittest
from types import SimpleNamespace

from municipio.adapters.les import (
    BOARD_PAGE,
    ENS_ID,
    LesAyuntamientoAdapter,
    normalize_edict,
    parse_municipal_page,
)


class FakeSession:
    def __init__(self):
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        if url == BOARD_PAGE:
            return SimpleNamespace(
                status_code=200,
                text='''<article id="post-27"><div class="entry-content">
                  <div class="wp-block-file"><a href="https://les.es/files/plan.pdf">Modificació NNSS</a></div>
                  <div class="wp-block-file"><a href="https://les.es/files/empleo.pdf">Bases plaça administrativa</a></div>
                </div></article>''',
                raise_for_status=lambda: None,
            )
        if url.endswith("/api/edictes"):
            page = kwargs["params"]["page"]
            data = [
                {"id_edicte": "100", "titol": "Modificació NNSS", "data_publicacio": "2026-03-10",
                 "classificacions": [{"concepte": "Matèries", "categoria": "Urbanisme"}]},
                {"id_edicte": "101", "titol": "Convocatòria d'una plaça", "data_publicacio": "2026-04-02",
                 "classificacions": [{"concepte": "Matèries", "categoria": "Personal"}]},
            ][page:page + 1]
            payload = {"totalEdictes": 2, "totalPages": 2, "currentPage": page, "edictes": data}
            return SimpleNamespace(status_code=200, json=lambda: payload, raise_for_status=lambda: None)
        if "/api/edictes/" in url:
            id_edicte = url.rsplit("/", 1)[1]
            payload = {"id_edicte": id_edicte, "titol": "detail", "documents": [], "adjunts": []}
            return SimpleNamespace(status_code=200, json=lambda: payload, raise_for_status=lambda: None)
        # Legacy archive is unavailable in this deterministic fixture.
        return SimpleNamespace(status_code=404, text="not found", raise_for_status=lambda: (_ for _ in ()).throw(RuntimeError("404")))


class LesAdapterTests(unittest.TestCase):
    def test_municipal_page_keeps_non_urbanism_notice(self):
        rows = parse_municipal_page('''<article id="post-27"><div class="entry-content">
            <div class="wp-block-file"><a href="https://les.es/a/pla.pdf">Planejament</a></div>
            <div class="wp-block-file"><a href="https://les.es/a/feina.pdf">Convocatòria plaça administrativa</a></div>
        </div></article>''')
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1]["titulo"], "Convocatòria plaça administrativa")
        self.assertEqual(rows[1]["fecha_publicacion"], None)

    def test_capture_follows_every_list_page_and_keeps_nonurbanism(self):
        session = FakeSession()
        adapter = LesAyuntamientoAdapter("les", {"session": session})
        result = adapter.read_anuncios("https://tauler.seu.cat/inici.do?idens=" + ENS_ID)
        self.assertEqual(len(result.anuncios), 4)
        ids = {row["id"] for row in result.anuncios}
        self.assertIn("les-etauler-100", ids)
        self.assertIn("les-etauler-101", ids)
        employment = next(row for row in result.anuncios if row["id"] == "les-etauler-101")
        self.assertEqual(employment["categoria"], "Personal")
        self.assertEqual(employment["fecha_publicacion"], "2026-04-02")
        self.assertEqual(adapter.last_capture["pages_visited"], 7)
        self.assertTrue(result.truncated)  # offered pre-2017 archives return 404

    def test_normalize_preserves_original_classifications_and_dates(self):
        record = normalize_edict(
            {"id_edicte": "7", "titol": "Anunci", "data_publicacio": "2026-02-01"},
            {"classificacions": [{"concepte": "Matèries", "categoria": "Contractació", "subcategoria": None}],
             "data_publicacio": "03/02/2026", "data_retirada": "14/02/2026", "documents": []},
        )
        self.assertEqual(record["categoria"], "Contractació")
        self.assertEqual(record["fecha_publicacion"], "2026-02-03")
        self.assertEqual(record["fecha_fin"], "2026-02-14")
        self.assertEqual(record["clasificaciones"][0]["categoria"], "Contractació")


if __name__ == "__main__":
    unittest.main()
