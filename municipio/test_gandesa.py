"""Deterministic tests for Gandesa's notice parsers and pagination."""
import unittest

from municipio.adapters.gandesa import (
    AVISOS_URL,
    GandesaAyuntamientoAdapter,
    _collect_pages,
    _parse_avisos_page,
    _parse_board_page,
)


class GandesaAnunciosTests(unittest.TestCase):
    def test_captures_non_urbanism_notice_and_source_metadata(self):
        page = """
        <main><ul class="avisos"><li class="avis informatiu vigent" id="avis-42">
          <div class="cos"><p class="meta"><span class="tag">Informatiu</span>
            <span>Des del 4 de maig</span></p>
            <h3>Exposició pública del cens electoral</h3>
            <p>El cens electoral resta exposat al públic fins al 12 de maig de 2026.</p>
            <section class="documents"><a href="/fitxers/abc">Document oficial (PDF)</a></section>
          </div>
        </li></ul></main>
        """
        rows = _parse_avisos_page(page, AVISOS_URL)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertIn("cens electoral", row["titulo"].lower())
        self.assertEqual(row["categoria"], "Informatiu")
        self.assertEqual(row["fecha_fin"], "2026-05-12")
        self.assertEqual(row["adjuntos"][0]["url"], "https://gandesa.cat/fitxers/abc")
        self.assertTrue(row["id"].startswith("gandesa-aviso-"))

    def test_follows_all_board_pages_and_deduplicates(self):
        first = """
        <main><article class="anunci"><h2>Convocatòria de personal</h2>
          <p>Selecció de personal municipal</p><a href="/doc/1">Bases</a></article>
          <a rel="next" href="?page=2">Següent</a></main>
        """
        second = """
        <main><article class="anunci"><h2>Aprovació d'una ordenança</h2>
          <p>Normativa municipal</p><a href="/doc/2">Edicte</a></article></main>
        """
        fetched = []

        def fetch(url):
            fetched.append(url)
            return first if len(fetched) == 1 else second

        rows, visited, incomplete = _collect_pages(
            "https://tauler.seu-e.cat/inici?idEns=4306400000", fetch, _parse_board_page
        )
        self.assertEqual(len(rows), 2)
        self.assertEqual(len(visited), 2)
        self.assertEqual(len(fetched), 2)
        self.assertFalse(incomplete)
        self.assertIn("Convocatòria", rows[0]["titulo"])
        self.assertIn("ordenança", rows[1]["titulo"])

    def test_live_notice_parser_returns_stable_id_for_same_record(self):
        page = '<li id="avis-7" class="avis informatiu"><h3>Avís municipal</h3></li>'
        one = _parse_avisos_page(page, AVISOS_URL)
        two = _parse_avisos_page(page, AVISOS_URL)
        self.assertEqual(one[0]["id"], two[0]["id"])


if __name__ == "__main__":
    unittest.main()
