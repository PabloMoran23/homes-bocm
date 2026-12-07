import unittest

from municipio.adapters.navalafuente import NavalafuenteAyuntamientoAdapter, TABLON


class _Response:
    def __init__(self, data, headers=None):
        self.data = data
        self.headers = headers or {}

    def json(self):
        return self.data

    def raise_for_status(self):
        return None


class _Session:
    def __init__(self):
        self.headers = {}

    def get(self, url, **kwargs):
        if url in {"https://www.navalafuente.org/ciudadanos/tablon-municipal/",
                   "https://www.navalafuente.org/bandos/"}:
            return _Response(None)
        if url == "https://www.navalafuente.org/tu-ayuntamiento/publicaciones-en-boletines-oficiales/":
            response = _Response(None)
            response.text = '<main><a href="/download/anuncio/">Anuncio</a></main>'
            return response
        raise AssertionError(url)


class NavalafuenteAdapterTests(unittest.TestCase):
    def make_adapter(self):
        adapter = NavalafuenteAyuntamientoAdapter("navalafuente")
        adapter.session = _Session()
        adapter._wp_categories = lambda: {4: "Tablón municipal", 8: "Bandos"}

        def get_json(url, params=None):
            if url.endswith("/categories") and params and params.get("slug"):
                slug = params["slug"]
                return ([{"id": 4 if slug == "tablon-municipal" else 8}], _Response(None))
            if url.endswith("/posts"):
                page = int(params["page"])
                cat = int(params["categories"])
                if cat == 4 and page == 1:
                    posts = [{"id": 101, "date": "2026-03-10T09:00:00", "link": "https://www.navalafuente.org/aviso/",
                              "title": {"rendered": "Corte de agua"}, "content": {"rendered": "<p>Aviso de servicio municipal.</p>"},
                              "excerpt": {"rendered": ""}, "categories": [4]}]
                    return posts, _Response(None, {"X-WP-TotalPages": "2"})
                if cat == 4 and page == 2:
                    posts = [{"id": 102, "date": "2026-03-11T09:00:00", "link": "https://www.navalafuente.org/licitacion/",
                              "title": {"rendered": "Licitación de obra"}, "content": {"rendered": "<p>Expediente 12/2026</p>"},
                              "excerpt": {"rendered": ""}, "categories": [4]}]
                    return posts, _Response(None, {"X-WP-TotalPages": "2"})
                return [], _Response(None, {"X-WP-TotalPages": "1"})
            raise AssertionError((url, params))

        adapter._get_json = get_json
        adapter._read_sede = lambda: ([], False)
        return adapter

    def test_notice_capture_includes_non_urbanism_and_archive_pages(self):
        result = self.make_adapter().read_anuncios(TABLON)
        ids = {row["id"] for row in result.anuncios}
        self.assertIn("navalafuente-wp-102", ids)
        tender = next(row for row in result.anuncios if row["id"] == "navalafuente-wp-102")
        self.assertEqual(tender["titulo"], "Licitación de obra")
        self.assertEqual(tender["fecha_publicacion"], "2026-03-11")
        self.assertEqual(tender["expediente"], "12/2026")
        self.assertFalse(result.truncated)

    def test_category_reader_visits_all_pages(self):
        adapter = self.make_adapter()
        rows, visited, truncated = adapter._category_posts("tablon-municipal", {4: "Tablón municipal"})
        self.assertEqual(visited, 2)
        self.assertEqual({row["id"] for row in rows}, {"navalafuente-wp-101", "navalafuente-wp-102"})
        self.assertFalse(truncated)


if __name__ == "__main__":
    unittest.main()
