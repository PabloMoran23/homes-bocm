import unittest
from unittest.mock import patch

from municipio.adapters.os_de_balaguer import BOARD, ENS, OsDeBalaguerAdapter


class OsDeBalaguerAdapterTests(unittest.TestCase):
    def test_paginates_and_keeps_non_urbanism_notices(self):
        calls = []

        def fake_json(url):
            calls.append(url)
            if "/edictes/" in url:
                uid = url.split("/edictes/")[1].split("?")[0]
                title = "Procés selectiu auxiliar" if uid == "a1" else "Aprovació POUM"
                return {"id_edicte": uid, "titol": title, "descripcio": "Anunci municipal",
                        "data_publicacio": "03/02/2025", "classificacions": [], "documents": [], "adjunts": []}
            if "page=1" in url:
                return {"totalEdictes": 2, "edictes": [{"id_edicte": "b2", "titol": "Aprovació POUM"}]}
            return {"totalEdictes": 2, "edictes": [{"id_edicte": "a1", "titol": "Procés selectiu auxiliar"}]}

        adapter = OsDeBalaguerAdapter("os-de-balaguer")
        with patch("municipio.adapters.os_de_balaguer.PAGE_SIZE", 1), patch(
            "municipio.adapters.os_de_balaguer._get_json", side_effect=fake_json
        ):
            result = adapter.read_anuncios(BOARD)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertTrue(any("auxiliar" in row["titulo"] for row in result.anuncios))
        self.assertTrue(any("page=1" in url for url in calls))

    def test_project_parser_requires_and_keeps_official_documents(self):
        html = '<html><head><title>POUM — Ajuntament</title></head><a href="plans/a.pdf">Plànols</a></html>'
        row, = OsDeBalaguerAdapter.parse_projects_page(html)
        self.assertEqual(row["documentos"][0]["url"], "https://www.osbalaguer.cat/ajuntament/informacio-urbanistica/plans/a.pdf")


if __name__ == "__main__":
    unittest.main()
