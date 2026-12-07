import unittest

from municipio.adapters.velez_blanco import ACTIVE_VIEW, parse_list_page, parse_notice_page, read_board


class VelezBlancoBoardTests(unittest.TestCase):
    def test_non_urban_notice_and_explicit_metadata(self):
        markup = '''
        <html><body><table><tr class="domino-viewentry"><td>
        <a href="/Servicios/Tablon/Tablon.nsf/abc/0123456789abcdef0123456789abcdef?OpenDocument">Bando de cierre de vía por fiestas</a>
        </td></tr></table></body></html>'''
        notices, next_page = parse_list_page(markup, "https://www.dipalme.org/list")
        self.assertIsNone(next_page)
        self.assertEqual(len(notices), 1)
        record = parse_notice_page('''
        <html><body>Tablón de Anuncios del Ayto. de Vélez Blanco
        Ayuntamiento de Vélez Blanco Secretaría Publicado: 10/27/2025
        Alcaldía - Bandos - Bando de cierre de vía por fiestas
        <div><b><u>A N U N C I O</u></b></div><p>El acceso se cerrará durante la verbena.</p>
        <table id="attachments"><tr><td>Adjunto</td></tr></table>
        <a href="/Servicios/Tablon/anexos.nsf/ABC/$file/bando.pdf">bando.pdf</a>
        </body></html>''', notices[0])
        self.assertEqual(record["id"], "velez-blanco-dipalme-0123456789abcdef0123456789abcdef")
        self.assertEqual(record["fecha_publicacion"], "2025-10-27")
        self.assertEqual(record["categoria"], "Alcaldía")
        self.assertEqual(record["procedimiento"], "Bandos")
        self.assertIn("El acceso se cerrará", record["descripcion"])
        self.assertEqual(record["adjuntos"][0]["url"], "https://www.dipalme.org/Servicios/Tablon/anexos.nsf/ABC/$file/bando.pdf")

    def test_reads_all_pages_and_deduplicates(self):
        first_url = ACTIVE_VIEW
        second_url = "https://www.dipalme.org/list?page=2"
        page1 = f'''<html><table><tr class="domino-viewentry"><td><a href="/db/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa?OpenDocument">Aviso de biblioteca</a></td></tr></table><a href="{second_url}">Next</a></html>'''
        page2 = f'''<html><table><tr class="domino-viewentry"><td><a href="/db/bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb?OpenDocument">Bando de fiestas</a></td></tr></table><a href="{second_url}">Next</a></html>'''
        details = {
            "https://www.dipalme.org/db/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa?OpenDocument": "Publicado: 01/08/2025 Alcaldía - Avisos - Aviso de biblioteca Adjunto",
            "https://www.dipalme.org/db/bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb?OpenDocument": "Publicado: 02/09/2025 Alcaldía - Bandos - Bando de fiestas Adjunto",
        }
        responses = {first_url: page1, second_url: page2, **details}

        def fake_fetch(url):
            return responses[url]

        result = read_board(
            "https://www.velezblanco.es/board",
            fetch=fake_fetch,
            sleep=lambda _: None,
            include_archive=False,
        )
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Aviso de biblioteca", "Bando de fiestas"})


if __name__ == "__main__":
    unittest.main()
