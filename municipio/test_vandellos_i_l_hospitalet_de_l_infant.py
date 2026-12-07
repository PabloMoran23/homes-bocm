import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.vandellos_i_l_hospitalet_de_l_infant import (
    BOARD_URL,
    read_etauler,
)


class EtaulerReaderTests(unittest.TestCase):
    def test_reads_all_pages_and_non_urbanism_notices(self):
        calls = []

        # The official transparency mirror exposes a further current item.
        mirror_html = '''<table id="_101_INSTANCE_x_dataTable"><tbody><tr>
          <td>Data publicació efectiva</td><td>Títol</td><td>Descripció</td><td>Enllaç</td>
          <td>Paraules clau</td><td>Data retirada efectiva</td><td>Número expedient</td><td>Extern</td><td>Codi ens origen</td><td>Nom ens origen</td>
        </tr><tr><td>04-03-2026</td><td>Bando municipal</td><td>Convocatòria d'una festa</td>
          <td><a href="https://seu-e.cat/documents/example.pdf">Enllaç edicte</a></td><td>Avisos</td>
          <td>20-03-2026</td><td>EXP-4</td><td>No</td><td></td><td></td></tr></tbody></table>'''
        def fake_json(url, payload=None):
            calls.append(url + " " + repr(payload))
            parsed = urlparse(url)
            query = parse_qs(parsed.query)
            if parsed.path.endswith("/edictes"):
                page = int(query["page"][0])
                state = (payload or {}).get("state", "0")
                ids = ["100"] if state == "1" else (["101"] if page == 0 else ["102"])
                count, pages = (1, 1) if state == "1" else (2, 2)
                descriptions = {"100": "Convocatòria de feina", "101": "Aprovació d'un pla urbanístic", "102": "Bando de festa major"}
                return {"totalEdictes": count, "totalPages": pages, "currentPage": page,
                        "edictes": [{"id_edicte": item_id, "titol": "Edicte",
                                     "descripcio": descriptions[item_id], "data_publicacio": "2026-03-04",
                                     "data_retirada": "2026-03-20", "tags": ["ACTIU" if state == "1" else "HISTORIC"]} for item_id in ids]}
            edicte_id = parsed.path.rsplit("/", 1)[-1]
            return {"id_edicte": edicte_id, "titol": "Edicte",
                    "descripcio": {"100": "Convocatòria de feina", "101": "Aprovació d'un pla urbanístic", "102": "Bando de festa major"}[edicte_id],
                    "data_publicacio": "04/03/2026", "data_retirada": "20/03/2026",
                    "classificacions": [{"concepte": "Matèries", "categoria": "Recursos humans", "subcategoria": None}],
                    "documents": [{"uuidEdicte": "abc-123"}], "adjunts": [], "referencias": []}

        result = read_etauler(get_json=fake_json, get_text=lambda _url: mirror_html)
        self.assertEqual(4, len(result.anuncios))
        self.assertEqual(1, result.clicks)
        self.assertFalse(result.truncated)
        self.assertEqual(BOARD_URL, result.board_url)
        active = next(row for row in result.anuncios if row["documento_id"] == "100")
        self.assertEqual("aoc-etauler-4316280001-100", active["id"])
        self.assertEqual("2026-03-04", active["fecha_publicacion"])
        self.assertEqual("Recursos humans", active["categoria"][0])
        self.assertEqual("Convocatòria de feina", active["descripcion"])
        self.assertIn("/documents/abc-123/info?ens=4316280001", active["attachments"][0]["url"])
        self.assertTrue(any(row["fuente"] == "seu-e-tauler" for row in result.anuncios))
        self.assertTrue(any("page=1" in call for call in calls))
        self.assertEqual(3, sum("/edictes/" in call for call in calls))

    def test_page_failure_keeps_rows_and_marks_truncated(self):
        def fake_json(url, payload=None):
            if "page=1" in url:
                raise OSError("temporary failure")
            if urlparse(url).path.endswith("/edictes"):
                if payload["state"] == "1":
                    return {"totalEdictes": 0, "totalPages": 0, "currentPage": 0, "edictes": []}
                return {"totalEdictes": 2, "totalPages": 2, "currentPage": 0, "edictes": [{"id_edicte": "1", "titol": "Bando"}]}
            return {"id_edicte": "1", "titol": "Bando"}

        result = read_etauler(get_json=fake_json, get_text=lambda _url: "")
        self.assertEqual(1, len(result.anuncios))
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
