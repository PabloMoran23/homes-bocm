import unittest

from municipio.adapters.masquefa import (
    BOARD_URL,
    MasquefaAyuntamientoAdapter,
    parse_notice_page,
)


def notice(source_id, title, category, published):
    return {
        "id_edicte": source_id,
        "titol": title,
        "descripcio": title + " descripción oficial",
        "data_publicacio": published,
        "data_retirada": None,
        "tags": ["ACTIU"],
        "classificacions": [
            {"concepte": "Tipus de Document", "categoria": "Publicació", "subcategoria": "Anunci"},
            {"concepte": "Matèries", "categoria": category, "subcategoria": None},
        ],
    }


class MasquefaAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved_with_original_category(self):
        rows, total = parse_notice_page({
            "totalEdictes": 1,
            "edictes": [notice("811920002_1", "Convocatòria de personal", "Govern", "2026-03-04")],
        })
        self.assertEqual(total, 1)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Govern")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-04")
        self.assertIn("Convocatòria de personal", rows[0]["titulo"])

    def test_reads_all_pages_and_deduplicates_by_stable_source_id(self):
        calls = []

        def fake_json(url):
            calls.append(url)
            if "/edictes?" in url:
                page = int(url.split("page=")[1].split("&", 1)[0])
                if page == 0:
                    return {"totalEdictes": 2, "edictes": [notice("811920002_1", "Anunci", "Urbanisme", "2026-03-04")]}
                if page == 1:
                    return {"totalEdictes": 2, "edictes": [notice("811920002_2", "Borsa de treball", "Govern", "2026-03-03")]}
                self.fail("unexpected page request")
            self.fail(f"unexpected detail call: {url}")

        adapter = MasquefaAyuntamientoAdapter("masquefa", {"get_json": fake_json})
        result = adapter.read_anuncios(BOARD_URL)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertNotEqual(result.anuncios[0]["id"], result.anuncios[1]["id"])
        self.assertEqual(result.anuncios[1]["categoria"], "Govern")
        self.assertEqual(sum("/edictes?" in url for url in calls), 2)
        self.assertIn("idEdicte=811920002_2", result.anuncios[1]["url"])

    def test_planning_record_uses_explicit_approval_date_without_geometry(self):
        rows = MasquefaAyuntamientoAdapter.parse_planning(
            "Aprovació inicial POUM Masquefa El Ple ... 19 de febrer de 2026"
        )
        self.assertEqual(rows[0]["fecha_aprob"], "2026-02-19")
        self.assertIsNone(rows[0]["lat"])
        self.assertIsNone(rows[0]["geometry"])


if __name__ == "__main__":
    unittest.main()
