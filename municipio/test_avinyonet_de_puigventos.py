import unittest

from municipio.adapters.avinyonet_de_puigventos import AvinyonetDePuigventosAdapter, parse_notice


class AvinyonetNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        row = parse_notice({"id_edicte": "1701230008_1", "titol": "Borsa de treball", "descripcio": "Convocatòria", "data_publicacio": "2026-03-02", "data_retirada": "2026-03-20", "classificacions": [{"concepte": "Tipus", "categoria": "Publicació"}]})
        self.assertEqual(row["titulo"], "Borsa de treball")
        self.assertEqual(row["categoria"][0]["categoria"], "Publicació")
        self.assertEqual(row["fecha_publicacion"], "2026-03-02")

    def test_pagination_visits_every_reported_page(self):
        calls = []
        def fake(url):
            calls.append(url)
            if "/edictes/id-" in url:
                return {"id_edicte": url.split("/edictes/")[1].split("?")[0], "titol": "Avis"}
            page = int(url.split("page=")[-1]) if "page=" in url else 0
            return {"totalEdictes": 11, "totalPages": 2, "currentPage": page, "edictes": [{"id_edicte": f"id-{page}-{i}", "titol": "Avis"} for i in range(10 if page == 0 else 1)]}
        result = AvinyonetDePuigventosAdapter.read_board("https://tauler.seu-e.cat/inici?idEns=1701230008", fetch=fake, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 11)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(sum("/edictes?" in call for call in calls), 2)


if __name__ == "__main__":
    unittest.main()
