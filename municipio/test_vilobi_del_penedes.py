import unittest

from municipio.adapters.vilobi_del_penedes import (
    BOARD_PAGE,
    E_TAULER_API,
    ENS_ID,
    VilobiDelPenedesAdapter,
    _expediente_from_title,
    parse_municipal_notice_page,
)


class _Response:
    def __init__(self, payload=None, text=""):
        self.payload = payload
        self.text = text

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class _PagedSession:
    def __init__(self):
        self.list_pages = []

    def get(self, url, **kwargs):
        if url == BOARD_PAGE or url.startswith("https://tauler.seu.cat/v2/inici?"):
            return _Response(text="<html><body>e-Tauler</body></html>")
        if url == f"{E_TAULER_API}/edictes/11":
            return _Response({"classificacions": [{"concepte": "Matèries", "categoria": "Ocupació", "subcategoria": "Borsa"}], "documents": []})
        if url == f"{E_TAULER_API}/edictes/12":
            return _Response({"classificacions": [{"concepte": "Matèries", "categoria": "Urbanisme", "subcategoria": None}], "documents": []})
        raise AssertionError(url)

    def post(self, url, **kwargs):
        self.list_pages.append(kwargs["params"]["page"])
        if kwargs["params"]["page"] == 0:
            return _Response({
                "totalPages": 2,
                "edictes": [{"id_edicte": "11", "titol": "Borsa de treball", "data_publicacio": "2025-01-03", "tags": ["ACTIU"]}],
            })
        return _Response({
            "totalPages": 2,
            "edictes": [{"id_edicte": "12", "titol": "Aprovació inicial del POUM", "data_publicacio": "14/02/2025", "tags": ["HISTORIC"]}],
        })


class VilobiAdapterTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_and_original_category(self):
        session = _PagedSession()
        adapter = VilobiDelPenedesAdapter("vilobi-del-penedes", session=session)
        result = adapter.read_anuncios(f"https://tauler.seu.cat/v2/inici?idEns={ENS_ID}")
        employment = next(row for row in result.anuncios if row.get("documento_id") == "11")
        self.assertEqual(employment["titulo"], "Borsa de treball")
        self.assertEqual(employment["categoria"], "Ocupació")
        self.assertEqual(employment["categorias_originales"][0]["subcategoria"], "Borsa")
        self.assertEqual(employment["fecha_publicacion"], "2025-01-03")
        self.assertFalse(result.truncated)

    def test_reads_all_reported_pages(self):
        session = _PagedSession()
        result = VilobiDelPenedesAdapter("vilobi-del-penedes", session=session).read_anuncios(
            f"https://tauler.seu.cat/v2/inici?idEns={ENS_ID}"
        )
        self.assertEqual(session.list_pages, [0, 1])
        self.assertEqual({row.get("documento_id") for row in result.anuncios if row.get("documento_id")}, {"11", "12"})
        self.assertEqual(next(row for row in result.anuncios if row.get("documento_id") == "12")["fecha_publicacion"], "2025-02-14")

    def test_municipal_page_notice_has_stable_id_and_no_invented_date(self):
        html = """
        <div class='subtitle'>Oferta pública d'ocupació de peó d'obres públiques</div>
        <div class='ddbbtext'><p>Presentació de currículum al SOC.</p></div>
        """
        row = parse_municipal_notice_page(html)[0]
        self.assertTrue(row["id"].startswith("vilobi-web-"))
        self.assertEqual(row["fecha_publicacion"], None)
        self.assertEqual(row["descripcion"], "Presentació de currículum al SOC.")

    def test_empty_municipal_page_does_not_create_notice(self):
        self.assertEqual(parse_municipal_notice_page("<html><body>Sense avisos</body></html>"), [])

    def test_extracts_only_an_explicit_expediente_reference(self):
        self.assertEqual(_expediente_from_title("3a QUOTA - EXP 2026-398"), "2026-398")
        self.assertIsNone(_expediente_from_title("Aprovació inicial del POUM"))
        self.assertIsNone(_expediente_from_title("Exposició pública del pressupost"))


if __name__ == "__main__":
    unittest.main()
