import unittest

from municipio.adapters.granja_de_torrehermosa import (
    BOARD_URL,
    GranjaDeTorrehermosaAyuntamientoAdapter,
    _pages,
    parse_payload,
)


def document(doc_id, title, published="03/07/2026 08:24:00"):
    return {
        "docId": str(doc_id), "docCveCodificado": f"hash-{doc_id}", "docNom": title,
        "docFpu": published, "docFca": "10/07/2026 23:59:00",
        "docUrl": f"/portal/verificarDocumentos.do?codigo=CSV{doc_id}",
        "docCve": f"CSV{doc_id}",
    }


class GranjaBoardTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_and_explicit_dates(self):
        payload = {
            "listaDocumentos": [document(8, "BANDO HORARIO PUNTO LIMPIO 2026")],
            "listaExpedientes": [], "listaSubsecciones": [],
        }
        [notice] = parse_payload(payload)
        self.assertEqual(notice["titulo"], "BANDO HORARIO PUNTO LIMPIO 2026")
        self.assertEqual(notice["fecha_publicacion"], "2026-07-03")
        self.assertEqual(notice["fecha_fin"], "2026-07-10")
        self.assertEqual(notice["url"], "https://accede.dip-badajoz.es/portal/verificarDocumentos.do?codigo=CSV8")
        self.assertTrue(notice["id"].startswith("badajoz-granja-"))

    def test_paginates_client_side_list_and_keeps_all_rows(self):
        all_rows = [document(i, f"aviso {i}") for i in range(23)]
        pages = list(_pages(all_rows, 10))
        self.assertEqual([len(page) for page in pages], [10, 10, 3])
        payload = {"listaDocumentos": all_rows, "listaExpedientes": [], "listaSubsecciones": []}
        notices = parse_payload(payload)
        self.assertEqual(len(notices), 23)
        self.assertEqual(len({row["id"] for row in notices}), 23)

    def test_reads_all_exposed_subsections(self):
        root = {
            "listaDocumentos": [document(i, f"raiz {i}") for i in range(11)],
            "listaExpedientes": [], "listaSubsecciones": [{"cod": "ARCHIVO"}],
        }
        archive = {
            "listaDocumentos": [document(100, "Aviso archivado")],
            "listaExpedientes": [], "listaSubsecciones": [],
        }
        adapter = GranjaDeTorrehermosaAyuntamientoAdapter("granja-de-torrehermosa")
        adapter._fetch_text = lambda *args, **kwargs: "<input value='csrf-test' name='CSRFToken'>"
        adapter._fetch_payload = lambda subsection, token, referer: {"TABLONVIRTUAL": root, "ARCHIVO": archive}[subsection]
        result = adapter.read_anuncios(BOARD_URL)
        self.assertEqual(len(result.anuncios), 12)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
