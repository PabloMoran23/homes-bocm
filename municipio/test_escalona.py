import unittest

from municipio.adapters.escalona import (
    BOARD_URL,
    EscalonaAyuntamientoAdapter,
    _detail_fields,
    _pagination_links,
    _rows,
)


def listing(title, board_id, dates, *, next_url=None):
    next_link = f'<a rel="next" href="{next_url}">Siguiente</a>' if next_url else ""
    return f'''<html><div class="card"><div class="card-header">Anuncios</div>
      <div class="card-body"><table><tr><td>
      <a href="javascript:abrirOriginal('AbC123==')">pdf</a>
      <a href="./Tablon.do?action=verAnuncio&amp;id={board_id}">info</a></td>
      <td>{title}</td><td>Periodo: {dates}</td></tr></table></div></div>{next_link}</html>'''


def detail(title, date_start, date_end, group="Anuncios", identifier="90871"):
    return f'''<html><table class="table table-bordered">
      <tr><td>Identificador</td><td>{identifier}</td></tr>
      <tr><td>Descripción</td><td>{title}</td></tr>
      <tr><td>Contenido</td><td>Publicación de información municipal</td></tr>
      <tr><td>Fecha inicio publicación</td><td>{date_start} 00:00</td></tr>
      <tr><td>Fecha fin publicación</td><td>{date_end} 23:59</td></tr>
      <tr><td>GRUPO</td><td>{group}</td></tr>
      <tr><td>Documento</td><td><a href="javascript:abrirOriginal('AbC123==')">PDF</a></td></tr>
      <tr><td>Certificado publicación</td><td></td></tr>
      </table></html>'''


class EscalonaAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields_and_dates(self):
        url = "https://sede.escalona.es/eAdmin/Tablon.do?action=verAnuncio&id=ABCD1234ABCD1234"
        parsed = _rows(
            listing("ACTA DEL PLENO ORDINARIO", "ABCD1234ABCD1234", "04/12/2026 - 20/12/2026"),
            BOARD_URL,
        )[0]
        fields = _detail_fields(detail("ACTA DEL PLENO ORDINARIO", "04/12/2026", "20/12/2026"))
        self.assertIn("ACTA DEL PLENO", parsed["titulo"])
        self.assertEqual("Anuncios", parsed["categoria"])
        self.assertEqual("90871", fields["identificador"])
        self.assertEqual("04/12/2026 00:00", fields["fecha inicio publicación"])
        self.assertEqual("2026-12-04", parsed["fecha_publicacion"])
        self.assertEqual(url, parsed["url"])
        self.assertTrue(parsed["adjuntos"][0]["url"].startswith("https://sede.escalona.es/"))

    def test_reads_all_explicitly_paginated_list_pages(self):
        second = "https://sede.escalona.es/eAdmin/Tablon.do?action=verAnuncios&page=2"
        page1 = listing("ACTA DEL PLENO ORDINARIO", "AAAABBBBCCCCDDDD", "04/12/2026 - 20/12/2026", next_url=second)
        page2 = listing("SUBASTA MUNICIPAL", "EEEEFFFFGGGGHHHH", "01/12/2026 - 31/12/2026")
        self.assertEqual([second], _pagination_links(page1, BOARD_URL))
        page2_url = "https://sede.escalona.es/eAdmin/Tablon.do?action=verAnuncio&id=EEEEFFFFGGGGHHHH"
        calls = []

        def fetch(url):
            calls.append(url)
            if url == BOARD_URL:
                return page1, "text/html"
            if url == second:
                return page2, "text/html"
            if "AAAABBBBCCCCDDDD" in url:
                return detail("ACTA DEL PLENO ORDINARIO", "04/12/2026", "20/12/2026", identifier="90871"), "text/html"
            if url == page2_url:
                return detail("SUBASTA MUNICIPAL", "01/12/2026", "31/12/2026", identifier="90872"), "text/html"
            raise AssertionError(url)

        adapter = EscalonaAyuntamientoAdapter("escalona")
        adapter._fetcher = fetch
        result = adapter.read_anuncios(BOARD_URL)
        self.assertEqual(2, len(result.anuncios))
        self.assertFalse(result.truncated)
        self.assertIn(second, calls)
        self.assertEqual(3, result.clicks)
        self.assertEqual({"escalona-anuncio-90871", "escalona-anuncio-90872"}, {r["id"] for r in result.anuncios})

    def test_detail_field_parser_ignores_empty_and_keeps_source_spelling(self):
        fields = _detail_fields(detail("NOTIFICACIÓN", "01/12/2026", "02/12/2026", "Edictos"))
        self.assertEqual("Edictos", fields["grupo"])
        self.assertEqual("PDF", fields["documento"])
        self.assertNotIn("certificado publicación", fields)


if __name__ == "__main__":
    unittest.main()
