import unittest

from municipio.adapters.calatayud import CalatayudAyuntamientoAdapter as A


WAIT_HTML = b"""<!DOCTYPE html>
<html lang="en"><head><title>One moment, please...</title></head>
<body>Please wait while we check your browser.</body></html>
"""

INVENTORY_HTML = (
    '<a href="/urbanismo/pgou">PLAN GENERAL</a>' * 2
    + '<a href="/normativa">Normas</a>'
)

DETAIL_HTML = (
    '<h1 class="titulo">Plan General</h1>'
    '<a href="/admin/resources/planos/a.pdf">archivos adjuntos</a>'
    '<a href="/admin/resources/planos/a.pdf">Normas</a>'
    '<a href="/rules.pdf">Rules</a>'
)


class CalatayudTests(unittest.TestCase):
    def test_inventory_and_grouping(self):
        self.assertEqual(A.discover(INVENTORY_HTML), ["https://www.calatayud.es/urbanismo/pgou"])
        row = A.parse_detail(DETAIL_HTML, A.SOURCE + "/pgou")
        self.assertEqual(len(row["documentos"]), 1)
        self.assertEqual(row["documentos"][0]["titulo"], "Normas")
        self.assertIsNone(row["fecha"])

    def test_missing_docs_fails(self):
        with self.assertRaises(ValueError):
            A.parse_detail('<h1 class="titulo">Plan General</h1>', A.SOURCE)

    def test_wait_page_is_detected(self):
        self.assertTrue(A.is_wait_page(WAIT_HTML))
        self.assertFalse(A.is_wait_page(INVENTORY_HTML))

    def test_fetch_retries_wait_page(self):
        calls = {"n": 0}
        sleeps = []

        def getter(url):
            calls["n"] += 1
            if calls["n"] == 1:
                return WAIT_HTML
            return INVENTORY_HTML.encode()

        html = A.fetch(A.SOURCE, getter=getter, sleeper=sleeps.append)
        self.assertEqual(html, INVENTORY_HTML.encode())
        self.assertEqual(calls["n"], 2)
        self.assertEqual(sleeps, [A.WAIT_SECONDS])
        self.assertEqual(A.discover(html), ["https://www.calatayud.es/urbanismo/pgou"])

    def test_fetch_gives_up_on_persistent_wait_page(self):
        with self.assertRaisesRegex(ValueError, "Municipal wait page"):
            A.fetch(A.SOURCE, getter=lambda url: WAIT_HTML, sleeper=lambda _s: None)


if __name__ == "__main__":
    unittest.main()
