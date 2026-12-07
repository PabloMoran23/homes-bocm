import unittest

from municipio.adapters.mirandilla import MirandillaAyuntamientoAdapter, parse_board_payload


class MirandillaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_category_dates_and_attachment(self):
        payload = {
            "listaSeccionesPadres": [{"nombre": "3.- Empleo Público"}],
            "listaSubsecciones": [],
            "listaExpedientes": [],
            "listaDocumentos": [{
                "docId": "204637", "docNom": "OFERTA DE EMPLEO MONITOR DEPORTIVO",
                "docFpu": "24/02/2026 13:49:05", "docFca": "",
                "docUrl": "/portal/verificarDocumentos.do?ent_id=1&amp;codigo=ABC",
                "docCve": "ABC", "docCveCodificado": "HASH", "codVerif": "VERIFY",
            }],
        }
        rows = parse_board_payload("TAB_EMP", payload, "https://accede.dip-badajoz.es/portal/noEstatica.do")
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["categoria"], "3.- Empleo Público")
        self.assertEqual(row["fecha_publicacion"], "2026-02-24")
        self.assertIsNone(row["fecha_fin"])
        self.assertEqual(row["adjuntos"][0]["url"], "https://accede.dip-badajoz.es/portal/verificarDocumentos.do?ent_id=1&codigo=ABC")
        self.assertTrue(row["id"].startswith("mirandilla-doc-"))

    def test_client_side_pagination_rows_are_all_returned(self):
        # The official endpoint supplies the complete section to DataTables,
        # which then displays 10 rows per client-side page. Do not stop at 10.
        docs = [{"docId": str(i), "docNom": f"Notice {i}", "docFpu": "01/03/2026", "docUrl": f"/document/{i}"} for i in range(1, 24)]
        payload = {"listaSeccionesPadres": [{"nombre": "1.- Anuncios"}], "listaSubsecciones": [], "listaExpedientes": [], "listaDocumentos": docs}
        rows = parse_board_payload("TAB_ANU", payload, "https://accede.dip-badajoz.es/board/")
        self.assertEqual(len(rows), 23)
        self.assertEqual(rows[-1]["documento_id"], "23")

    def test_expediente_and_plan_dates_are_explicit_only(self):
        payload = {"listaSeccionesPadres": [], "listaSubsecciones": [], "listaDocumentos": [], "listaExpedientes": [{
            "idExp": "463", "expedienteCodificado": "CODE", "anno": "2020", "codigo": "2",
            "nombre": "DOCUMENTOS VARIOS", "fechaCreacion": "07/02/2020",
            "fechaPublicacion": "14/10/2020", "fechaCaducidad": "", "tipoDes": "Expedientes varios",
        }]}
        row = parse_board_payload("TAB_AYU", payload, "https://example.test/board/")[0]
        self.assertEqual(row["fecha_creacion"], "2020-02-07")
        self.assertEqual(row["procedimiento"], "Expedientes varios")
        self.assertEqual(row["fecha_publicacion"], "2020-10-14")
        self.assertIsNone(row["fecha_fin"])

    def test_sitex_requires_verified_current_plan(self):
        html = """Mirandilla Plan General Municipal Vigente Fecha AD 19/12/2019
        Fecha de publicación AD 11/06/2020 11/03/2020 Depósito en el Registro Administrativo de Instrumentos"""
        rows = MirandillaAyuntamientoAdapter.parse_planning(html)
        self.assertEqual(rows[0]["fecha_aprob"], "2019-12-19")
        self.assertEqual(rows[0]["fecha_publicacion"], "2020-06-11")
        self.assertEqual(rows[0]["fecha_deposito"], "2020-03-11")
        with self.assertRaises(ValueError):
            MirandillaAyuntamientoAdapter.parse_planning("Mirandilla Plan General Municipal en tramitación")


if __name__ == "__main__":
    unittest.main()
