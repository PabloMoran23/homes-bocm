import unittest

from municipio.adapters.el_pont_de_suert import (
    ElPontDeSuertAyuntamientoAdapter,
    parse_etauler_page,
    read_etauler,
)


BOARD = "https://tauler.seu-e.cat/inici?idEns=2517340003"


def item(notice_id, title, *, tags=None, date="2026-12-03", classifications=None):
    return {
        "id_edicte": str(notice_id),
        "titol": title,
        "descripcio": "Publicació de la convocatòria i termini de reclamacions.",
        "data_publicacio": date,
        "data_retirada": None,
        "tags": tags or ["ACTIU"],
        "classificacions": classifications or [
            {"concepte": "Matèries", "categoria": "Recursos Humans", "subcategoria": "Dotació de personal"},
            {"concepte": "Tipus de documents", "categoria": "Publicació", "subcategoria": "Edicte"},
        ],
    }


class ElPontDeSuertNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        source = item("662861", "Procés selectiu d'Oficial d'Obres")
        rows = parse_etauler_page({"edictes": [source]}, BOARD)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["categoria"], "Recursos Humans")
        self.assertEqual(row["procedimiento"], "Edicte")
        self.assertEqual(row["fecha_publicacion"], "2026-12-03")
        self.assertEqual(row["id"], "etauler-2517340003-662861")
        self.assertTrue(row["url"].startswith("https://"))
        self.assertEqual(row["classificacions"], source["classificacions"])

    def test_reads_all_pages_and_marks_unavailable_archive(self):
        calls = []

        def fake_get(url, params):
            calls.append(dict(params))
            page = params["page"]
            # The live archive GET bug is reproducible: state=2 returns the
            # first active page, so the reader must retain truncation state.
            if params.get("state") == "2":
                return {"currentPage": 0, "totalPages": 2, "totalEdictes": 2,
                        "edictes": [item("10", "Procés selectiu"), item("11", "Aprovació d'ordenança")]}
            if page == 0:
                return {"currentPage": 0, "totalPages": 2, "totalEdictes": 3,
                        "edictes": [item("10", "Procés selectiu"), item("11", "Aprovació d'ordenança")]}
            return {"currentPage": 1, "totalPages": 2, "totalEdictes": 3,
                    "edictes": [item("12", "Subvencions per a entitats", date="2026-11-28")]}

        result = read_etauler(BOARD, get_json=fake_get, page_size=2)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.clicks, 1)
        self.assertTrue(result.truncated)
        self.assertEqual([x["page"] for x in calls if "state" not in x], [0, 1])
        self.assertTrue(any(x.get("state") == "2" for x in calls))

    def test_planning_record_is_linked_to_official_rpuc_dossier(self):
        html = '''<a href="https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/221435">
        Normes subsidiàries del planejament [Text refós. 2005]</a>'''
        row = ElPontDeSuertAyuntamientoAdapter.parse_planning_page(html)[0]
        self.assertEqual(row["rpuc_id"], "221435")
        self.assertIsNone(row["fecha_publicacion"])
        self.assertIsNone(row["geometry"])


if __name__ == "__main__":
    unittest.main()
