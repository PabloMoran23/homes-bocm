"""Deterministic tests for L'Armentera's public notice adapter."""
import unittest
from unittest.mock import patch

from municipio.adapters import l_armentera


class FakeResponse:
    def __init__(self, value=None, text="", url=""):
        self.value = value
        self.text = text
        self.url = url

    def raise_for_status(self):
        return None

    def json(self):
        return self.value


class FakeSession:
    def __init__(self):
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append(url)
        if url == l_armentera.ETAILER_API:
            return FakeResponse({"totalEdictes": 2, "totalPages": 2, "currentPage": 0, "edictes": [
                {"id_edicte": "1701180001_100", "titol": "Aprovació d'una norma", "descripcio": "Reglament municipal", "data_publicacio": "2026-03-04", "data_retirada": "2026-04-04", "tags": ["ACTIU"], "classificacions": []}
            ]})
        if url == l_armentera.ETAILER_API + "&page=1":
            return FakeResponse({"totalEdictes": 2, "totalPages": 2, "currentPage": 1, "edictes": [
                {"id_edicte": "1701180001_101", "titol": "Convocatòria de plaça d'administratiu", "descripcio": "Procés selectiu municipal", "data_publicacio": "2026-02-01", "data_retirada": "2026-02-20", "tags": ["HISTORIC"], "classificacions": [{"concepte": "Matèries", "categoria": "Recursos Humans", "subcategoria": "Dotació de personal"}]}
            ]})
        if "/api/edictes/1701180001_100?" in url:
            return FakeResponse({"id_edicte": "1701180001_100", "titol": "Aprovació d'una norma", "descripcio": "Reglament municipal", "classificacions": [{"concepte": "Matèries", "categoria": "Ordenances i reglaments", "subcategoria": None}], "documents": [{"uuidEdicte": "doc-100"}], "adjunts": [], "tags": ["ACTIU"], "data_publicacio": "04/03/2026", "data_retirada": "04/04/2026"})
        if "/api/edictes/1701180001_101?" in url:
            return FakeResponse({"id_edicte": "1701180001_101", "titol": "Convocatòria de plaça d'administratiu", "descripcio": "Procés selectiu municipal", "classificacions": [{"concepte": "Matèries", "categoria": "Recursos Humans", "subcategoria": "Dotació de personal"}], "documents": [], "adjunts": [], "tags": ["HISTORIC"], "data_publicacio": "01/02/2026", "data_retirada": "20/02/2026"})
        if url == l_armentera.MUNICIPAL_EDICTES_URL:
            return FakeResponse(text='<html><main><p>No hi ha altres edictes.</p></main></html>', url=url)
        raise AssertionError(f"Unexpected URL {url}")


class LArmenteraAdapterTests(unittest.TestCase):
    def test_reads_all_pages_and_preserves_non_urbanism_notice(self):
        session = FakeSession()
        with patch.object(l_armentera.requests, "Session", return_value=session):
            result = l_armentera.LArmenteraAyuntamientoAdapter().read_anuncios(l_armentera.BOARD_URL)

        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        by_id = {row["documento_id"]: row for row in result.anuncios}
        self.assertEqual(by_id["1701180001_100"]["fecha_publicacion"], "2026-03-04")
        self.assertEqual(by_id["1701180001_100"]["fuente_original"], "etauler")
        self.assertEqual(by_id["1701180001_100"]["adjuntos"][0]["url"], f"{l_armentera.API_BASE}/documents/doc-100/info?ens=1701180001")
        employment = by_id["1701180001_101"]
        self.assertEqual(employment["categoria"], "Recursos Humans")
        self.assertEqual(employment["subcategoria"], "Dotació de personal")
        self.assertIn("Convocatòria", employment["titulo"])
        self.assertTrue(any("&page=1" in call for call in session.calls))

    def test_municipal_mirror_keeps_only_municipal_pdf_records(self):
        html = '''<html><main>
          <div><h3><a href="/wp-content/uploads/2026/05/20268503532.pdf">AJUNTAMENT DE L’ARMENTERA – Bases de subvenció</a></h3>
          <p>Exercici: 2026 Bop: 85-0 Edicte: 3532</p></div>
          <div><a href="https://armentera.cat/wp-content/uploads/2026/05/other.pdf">AJUNTAMENT DE VILADAMAT – Avís</a></div>
        </main></html>'''
        rows = l_armentera.parse_municipal_edictes(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["bop_referencia"], "BOP 85; edicte 3532")
        self.assertIsNone(rows[0]["fecha_publicacion"])

    def test_planning_inventory_has_stable_document_ids(self):
        html = '<main><a href="/wp-content/uploads/2026/03/nnss.pdf">NNSS 2005</a></main>'
        one = l_armentera.parse_planning_inventory(html)
        two = l_armentera.parse_planning_inventory(html)
        self.assertEqual(one, two)
        self.assertEqual(one[0]["codigo_ine"], "17011")
        self.assertFalse(one[0]["publication_ready"])


if __name__ == "__main__":
    unittest.main()
