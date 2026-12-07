import unittest
from unittest.mock import patch

from municipio.adapters.montmelo import MontmeloAyuntamientoAdapter as Adapter


class FakeResponse:
    def __init__(self, value):
        self.value = value

    def raise_for_status(self):
        return None

    def json(self):
        return self.value


class FakeSession:
    def __init__(self, pages):
        self.pages = pages
        self.calls = []

    def get(self, url, *, params, **kwargs):
        page = params["page"]
        self.calls.append((url, dict(params)))
        return FakeResponse(self.pages[page])


class MontmeloAdapterTests(unittest.TestCase):
    def test_paginates_all_archive_pages_and_keeps_employment_notice(self):
        pages = {
            0: {"totalEdictes": 2, "edictes": [{
                "id_edicte": "101", "titol": "Acta del procés selectiu d'operari",
                "descripcio": "Acta del tribunal", "data_publicacio": "2026-03-01",
                "data_retirada": "2026-03-15", "tags": ["HISTORIC"],
                "classificacions": [{"concepte": "Matèries", "categoria": "Recursos Humans",
                                     "subcategoria": None, "tipus": 2}],
            }]},
            1: {"totalEdictes": 2, "edictes": [{
                "id_edicte": "102", "titol": "Edicte vehicles abandonats",
                "descripcio": "Exposició pública", "data_publicacio": "2026-02-25",
                "classificacions": [{"concepte": "Tipus de documents", "categoria": "Edicte"}],
            }]},
        }
        session = FakeSession(pages)
        details = {
            "101": {"id_edicte": "101", "documents": [{"uuidEdicte": "doc-101"}],
                    "adjunts": [{"uuid": "att-101", "descripcio": "Acta signada"}]},
            "102": {"id_edicte": "102", "documents": []},
        }

        def fake_detail(_session, url):
            eid = url.split("/edictes/")[1].split("?")[0]
            return details[eid]

        with patch.object(Adapter, "_get_json", fake_detail), patch.object(
            Adapter, "PAGE_SIZE", 1
        ):
            result = Adapter.read_archive(session=session, detail_workers=2)

        self.assertEqual(len(session.calls), 2)
        self.assertEqual([call[1]["page"] for call in session.calls], [0, 1])
        self.assertTrue(all(call[1]["size"] == 1 for call in session.calls))
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["id"] for row in result.anuncios},
                         {"montmelo-etauler-101", "montmelo-etauler-102"})
        employment = next(row for row in result.anuncios if row["documento_id"] == "101")
        self.assertEqual(employment["fecha_publicacion"], "2026-03-01")
        self.assertEqual(employment["fecha_fin"], "2026-03-15")
        self.assertEqual(employment["clasificaciones_originales"][0]["categoria"], "Recursos Humans")
        self.assertEqual(len(employment["adjuntos"]), 2)
        self.assertTrue(all(a["url"].startswith("https://tauler.seu-e.cat/api/documents/")
                            for a in employment["adjuntos"]))

    def test_stable_record_id_and_undocumented_dates_remain_empty(self):
        record = {"id_edicte": "55", "titol": "Anunci municipal", "classificacions": []}
        first = Adapter._etauler_record(record)
        second = Adapter._etauler_record(dict(record))
        self.assertEqual(first["id"], second["id"])
        self.assertIsNone(first["fecha_publicacion"])
        self.assertIsNone(first["fecha_fin"])

    def test_poum_parser_emits_verified_project_and_document_links(self):
        html = """
        <h1>Pla d'Ordenació Urbanística Municipal de Montmeló (POUM)</h1>
        <p>La Comissió Territorial d'Urbanisme de Barcelona, en la sessió de
        8 de març de 2012, va adoptar l'aprovació definitiva.</p>
        <a href="/media/poum.pdf">POUM</a><a href="https://dtes.gencat.cat/rpucportal/">RPUC</a>
        """
        row = Adapter.parse_poum(html)[0]
        self.assertEqual(row["fecha_acuerdo"], "2012-03-08")
        self.assertEqual(row["fecha_publicacion"], "2012-05-25")
        self.assertEqual(len(row["documentos"]), 2)
        self.assertFalse(row["publication_ready"])

    def test_poum_parser_rejects_missing_official_approval_evidence(self):
        with self.assertRaises(ValueError):
            Adapter.parse_poum("<h1>Pla d'Ordenació Urbanística Municipal</h1>")


if __name__ == "__main__":
    unittest.main()
