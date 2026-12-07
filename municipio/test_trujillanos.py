import unittest

from municipio.adapters.trujillanos import TrujillanosAyuntamientoAdapter, parse_notice


BOARD = "https://accede.dip-badajoz.es/portal/noEstatica.do?ent_id=43&idioma=1&opc_id=268&pes_cod=6"


class TrujillanosNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_title_source_and_date(self):
        row = parse_notice(
            {
                "docId": "162694",
                "docNom": "MESA CONTRATACION.KIOSKO LA PLAZA doc",
                "docFpu": "05/11/2026 14:58:56",
                "docUrl": "/portal/verificarDocumentos.do?ent_id=43&amp;opcion=verificar&amp;codigo=RXQWR",
                "docCve": "RXQWR",
                "docCveCodificado": "aabb",
            },
            "1. - Ayuntamiento",
            BOARD,
        )
        self.assertIn("MESA CONTRATACION", row["titulo"])
        self.assertEqual("2026-11-05", row["fecha_publicacion"])
        self.assertEqual("trujillanos-accede-162694", row["id"])
        self.assertEqual("https://accede.dip-badajoz.es/portal/verificarDocumentos.do?ent_id=43&opcion=verificar&codigo=RXQWR", row["url"])
        self.assertIsNone(row["categoria"])

    def test_read_traverses_all_sections_and_all_records_across_display_pages(self):
        class FakeResponse:
            def __init__(self, *, content=b"", url=BOARD, payload=None):
                self.content, self.url, self._payload = content, url, payload

            def raise_for_status(self):
                return None

            def json(self):
                return self._payload

        class FakeSession:
            def __init__(self):
                self.sections = []

            def get(self, url, **kwargs):
                return FakeResponse(content=b'<input name="CSRFToken" value="token">')

            def post(self, url, *, data, **kwargs):
                code = data["subseccion"]
                self.sections.append(code)
                if code == "TABLONVIRTUAL":
                    payload = {"listaSubsecciones": [{"cod": "TAB_AYU", "nombre": "Ayuntamiento"}, {"cod": "TAB_ARCH", "nombre": "Archivo"}]}
                else:
                    # The portal's API returns the full collection in one response;
                    # the visible table paginates these rows in the browser.
                    n = 12 if code == "TAB_AYU" else 2
                    payload = {
                        "listaSubsecciones": [],
                        "listaDocumentos": [
                            {"docId": f"{code}-{i}", "docNom": f"Notice {i}", "docFpu": "01/02/2025", "docUrl": f"/verify?id={code}-{i}"}
                            for i in range(n)
                        ],
                        "listaExpedientes": [],
                    }
                return FakeResponse(payload=payload)

        fake = FakeSession()
        original = __import__("municipio.adapters.trujillanos", fromlist=["requests"]).requests.Session
        try:
            __import__("municipio.adapters.trujillanos", fromlist=["requests"]).requests.Session = lambda: fake
            result = TrujillanosAyuntamientoAdapter("trujillanos").read_anuncios(BOARD)
        finally:
            __import__("municipio.adapters.trujillanos", fromlist=["requests"]).requests.Session = original
        self.assertEqual(["TABLONVIRTUAL", "TAB_AYU", "TAB_ARCH"], fake.sections)
        self.assertEqual(14, len(result.anuncios))
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
