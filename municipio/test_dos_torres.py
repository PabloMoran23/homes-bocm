import unittest

from municipio.adapters.dos_torres import _collect_pages, _iso_date, _record


class DosTorresNoticeParserTests(unittest.TestCase):
    def test_non_urbanism_employment_notice_preserves_source_fields(self):
        item = {
            "id": "23920",
            "attributes": {
                "titulo": "PLAZA POLICIA LOCAL. LISTADO DEFINITIVO",
                "descripcion": "Listado definitivo de aspirantes",
                "categoria": "Selección, promoción y regulación de las condiciones de trabajo del personal funcionario y laboral",
                "emitidoPor": "AYUNTAMIENTO DE DOS TORRES",
                "fecha": "Mon Sep 14 09:50:54 CEST 2026",
            },
            "relationships": {"documentosAnuncio": {"data": [{"type": "documentos", "id": "23919"}]}},
        }
        rec = _record(item, {"23919": "ANUNCIO_BOP.pdf"}, "https://example.test/page/1")
        self.assertEqual(rec["id"], "dos-torres-eprinsa-edictos-23920")
        self.assertEqual(rec["categoria"], item["attributes"]["categoria"])
        self.assertEqual(rec["fecha_publicacion"], "2026-09-14")
        self.assertEqual(rec["adjuntos"][0]["titulo"], "ANUNCIO_BOP.pdf")
        self.assertEqual(rec["adjuntos"][0]["url"], "https://dostorres-ofvirtual.e-admin.es/apisolicitador/secureApp/tablon/documento/23919")

    def test_pagination_merges_distinct_pages_and_deduplicates(self):
        def notice(identifier):
            return {
                "id": identifier,
                "attributes": {"titulo": f"AVISO {identifier}", "fecha": "Tue Oct 06 13:30:00 CEST 2026"},
                "relationships": {"documentosAnuncio": {"data": []}},
            }

        first_page = [notice(str(i)) for i in range(1, 9)]
        second_page = [notice("8"), notice("9"), notice("10")]
        calls = []

        def fetch_page(page, vigencia):
            calls.append((page, vigencia))
            return {"data": first_page if page == 1 else second_page,
                    "meta": {"totalCount": 10}, "included": []}

        rows, pages, truncated = _collect_pages(fetch_page, "N")
        self.assertEqual(calls, [(1, "N"), (2, "N")])
        self.assertEqual(pages, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 10)
        self.assertIn("dos-torres-eprinsa-edictos-10", rows)

    def test_unparseable_date_is_not_invented(self):
        self.assertIsNone(_iso_date("fecha desconocida"))


if __name__ == "__main__":
    unittest.main()
