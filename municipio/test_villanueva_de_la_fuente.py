import unittest

from municipio.adapters.villanueva_de_la_fuente import parse_archive_page, read_archive


class VillanuevaArchiveTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = """
        <main><table><tr><td>05/12/2022</td><td>
        <a href="/vacantes-de-policia-local/">Convocatoria de empleo público</a>
        </td></tr></table></main>
        """
        rows = parse_archive_page(
            page,
            "https://villanuevadelafuente.es/ayuntamiento/empleo/empleo-publico/",
            "https://villanuevadelafuente.es/ayuntamiento/empleo/empleo-publico/",
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Empleo público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2022-12-05")
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")

    def test_reads_all_archive_pages(self):
        source = "https://villanuevadelafuente.es/ayuntamiento/empleo/empleo-publico/"
        pages = {
            source: '<main><a href="/aviso-uno/">Aviso uno</a></main><a href="?_page=2">2</a>',
            source + "?_page=2": '<main><a href="/aviso-dos/">Aviso dos</a></main>',
        }
        visited = []

        def fetch(url):
            visited.append(url)
            return pages[url]

        rows, count, truncated = read_archive(source, fetch=fetch)
        self.assertEqual(count, 2)
        self.assertEqual(len(visited), 2)
        self.assertEqual({row["titulo"] for row in rows}, {"Aviso uno", "Aviso dos"})
        self.assertFalse(truncated)


if __name__ == "__main__":
    unittest.main()
