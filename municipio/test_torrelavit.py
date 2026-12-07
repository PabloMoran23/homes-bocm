import unittest

from municipio.adapters.torrelavit import BOARD_URL, EMPLOYMENT_URL, ENS_ID, parse_evidence, parse_employment_list, parse_notice, parse_projects, read_board


class _Response:
    def __init__(self, value):
        self.value = value
        self.text = value if isinstance(value, str) else ""
        self.url = EMPLOYMENT_URL

    def raise_for_status(self):
        return None

    def json(self):
        return self.value


class _Session:
    def __init__(self):
        self.page_calls = []
        self.detail_calls = []

    def get(self, url, *, params=None, headers, timeout):
        if url == EMPLOYMENT_URL:
            return _Response('''<div class="article"><div class="ddbbtext"><h2>- Procés selectiu municipal</h2><ul>
                <li><a href="/media/repository/call.pdf">Anunci convocatòria</a></li>
                <li><a href="/media/repository/model.docx">Sol·licitud</a></li>
                <li><a href="/media/repository/bases.pdf">Bases</a></li>
                <li><a href="/media/repository/result.pdf">Acord final</a></li>
                </ul></div></div>''')
        if url.endswith("/evidencia"):
            return _Response('<Evidencia><Parametre nom="EXPEDIENT">EXP-2026/4</Parametre><Parametre nom="FITXER">edite.pdf</Parametre></Evidencia>')
        if url.endswith("/edictes"):
            page = params["page"]
            self.page_calls.append(page)
            items = [
                {
                    "id_edicte": "9001", "titol": "Subvencions per a llibres escolars",
                    "descripcio": "Concessió d'ajuts escolars.", "data_publicacio": "2026-04-03",
                    "data_retirada": "2026-05-03", "tags": ["ACTIU"],
                },
                {
                    "id_edicte": "9002", "titol": "Aprovació inicial del POUM",
                    "data_publicacio": "04/04/2026", "data_retirada": "04/05/2026",
                    "classificacions": [{"concepte": "Matèries", "categoria": "Urbanisme"}],
                },
            ]
            selected = items[page:page + 1]
            return _Response({"totalEdictes": 2, "totalPages": 2, "currentPage": page, "edictes": selected})
        notice_id = url.rsplit("/", 1)[-1]
        self.detail_calls.append(notice_id)
        return _Response({
            "id_edicte": notice_id,
            "classificacions": [{"concepte": "Procedència", "categoria": "Interna"}],
            "documents": [{"uuidEdicte": f"doc-{notice_id}", "uuidDiligencia": None}],
            "adjunts": [{"uuid": f"attachment-{notice_id}", "descripcio": "Bases"}],
        })


class TorrelavitAdapterTests(unittest.TestCase):
    def test_reads_every_page_and_keeps_non_urbanism_notice(self):
        session = _Session()
        result = read_board(BOARD_URL, session=session, page_size=1)

        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 3)  # two API pages plus the separate official personnel list
        self.assertEqual(session.page_calls, [0, 1])
        self.assertEqual(len(result.anuncios), 4)
        subsidy = result.anuncios[0]
        self.assertEqual(subsidy["titulo"], "Subvencions per a llibres escolars")
        self.assertEqual(subsidy["fecha_publicacion"], "2026-04-03")
        self.assertEqual(subsidy["fecha_fin"], "2026-05-03")
        self.assertEqual(subsidy["id"], f"etauler-{ENS_ID}-9001")
        self.assertIn("/documents/doc-9001/info?ens=", subsidy["adjuntos"][0]["url"])
        self.assertEqual(subsidy["expediente"], "EXP-2026/4")
        self.assertEqual(subsidy["fichero"], "edite.pdf")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-04-04")
        self.assertEqual(result.anuncios[2]["categoria"], "Convocatòries de personal")
        self.assertEqual(result.anuncios[2]["fecha_publicacion"], None)
        self.assertEqual(result.anuncios[3]["titulo"], "Acord final")

    def test_parser_preserves_published_classification_and_stable_id(self):
        item = {
            "id_edicte": "14", "titol": "Edicte", "data_publicacio": "2026-01-02",
            "classificacions": [{"concepte": "Matèries", "categoria": "Govern"}],
        }
        first = parse_notice(item)
        second = parse_notice(dict(item))
        self.assertEqual(first["id"], second["id"])
        self.assertEqual(first["categoria"], "Matèries / Govern")
        self.assertEqual(first["clasificaciones_originales"][0]["categoria"], "Govern")
        self.assertEqual(first["fecha_fin"], None)

    def test_extracts_file_and_expediente_from_public_evidence(self):
        evidence = '<Evidencia><Parametre nom="FITXER">anunci.pdf</Parametre><Parametre nom="EXPEDIENT">2026/12</Parametre></Evidencia>'
        self.assertEqual(parse_evidence(evidence), {"fichero": "anunci.pdf", "expediente": "2026/12"})

    def test_employment_parser_keeps_primary_call_and_every_listed_document(self):
        html = '''<div class="article"><div class="ddbbtext"><h2>- Obertura plaça municipal</h2><ul>
          <li><a href="/media/repository/call.pdf">Anunci</a></li>
          <li><a href="/media/repository/model.pdf">Model</a></li>
          <li><a href="/media/repository/bases.pdf">Bases</a></li>
          <li><a href="/media/repository/result.pdf">Resultat</a></li></ul></div></div>'''
        rows = parse_employment_list(html)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["titulo"], "Obertura plaça municipal")
        self.assertEqual(len(rows[0]["adjuntos"]), 3)
        self.assertEqual(rows[1]["url"], "https://www.torrelavit.cat/media/repository/result.pdf")

    def test_project_inventory_deduplicates_duplicate_navigation_links(self):
        html = '''<a href="/tramits-i-gestions/projectes/obra">- Projecte d'obra</a>
                  <a href="/tramits-i-gestions/projectes/obra">- Projecte d'obra</a>'''
        rows = parse_projects(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["codigo_ine"], "08287")


if __name__ == "__main__":
    unittest.main()
