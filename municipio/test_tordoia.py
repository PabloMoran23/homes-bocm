import unittest

from municipio.adapters.tordoia import parse_notice_list


class TordoiaNoticeParserTests(unittest.TestCase):
    def test_pagination_page_has_multiple_notices_including_non_urbanism(self):
        page = '''<html><title>Tablón de anuncios</title><ul>
        <li><span>SECRETARIA</span><time>23/11/2026</time><a href="/sxc/es/informacion/tablon/2026/ANUNCIO_PROG_20261123100000164.html">APROBACION INICIAL MOD. ORDENANZA FISCAL</a></li>
        <li><span>SECRETARIA</span><time>18/11/2026</time><a href="/sxc/es/informacion/tablon/2026/ANUNCIO_PROG_20261117140027937.html">LEVANTAMIENTO ACTAS PREVIAS OCUPACION</a></li>
        </ul></html>'''
        rows = parse_notice_list(page, "https://sede.tordoia.gal/sxc/es/informacion/tablon/index.html?page=2")
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["id"], "tordoia-board-20261123100000164")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-23")
        self.assertIn("ORDENANZA", rows[0]["titulo"])
        self.assertIn("OCUPACION", rows[1]["titulo"])
        self.assertTrue(all("page=2" in row["pagina_fuente"] for row in rows))


if __name__ == "__main__":
    unittest.main()
