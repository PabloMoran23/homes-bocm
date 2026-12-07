"""Deterministic parser and pagination tests for Alanís public notice feeds."""
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlparse

from municipio.adapters.alanis import (
    BANDO_LISTS,
    MUNICIPAL_BOARD,
    OFFICIAL_MIRROR,
    ROAD_INVENTORY_PAGE,
    parse_municipal_publication,
    AlanisAyuntamientoAdapter,
    parse_board_page,
    parse_bandos_page,
)


def board_page(rows, page=1, pages=2):
    rendered = []
    for ref, category, title, origin, published, expires in rows:
        rendered.append(
            "<tr><td class='hidden'>41002</td><td class='hidden'>{}</td>"
            "<td class='hidden'>{}</td><td class='hidden'>/tablon-1.0/servlet/obtenerAnuncio?idAnuncio={}</td>"
            "<td class='hidden'>C</td><td>{}</td><td>{}</td><td>{}</td>"
            "<td class='hidden'>C</td><td class='hidden'>permanent-{}</td><td>{}</td></tr>".format(
                ref, category, ref, title, origin, published, ref, expires
            )
        )
    pager = ""
    if page < pages:
        pager = f'<form><a href="/tablon-1.0/do/anuncio/listado?d-16544-p={page + 1}&amp;ine=41002">&gt;</a></form>'
    return '<table class="tablaGrid">' + "".join(rendered) + "</table>" + pager


def bandos_page(title="Bando: Aviso de empleo", slug="Bando-Aviso-de-empleo", date="02/05/2026", total=1):
    return f'''<div>Resultados del 1 al {total} de {total}</div><ul>
    <li class="elementoListado"><div class="contenido_elemento"><a class="enlace_elemento"
    title="{title}" href="/municipio/noticias/{slug}/">Leer +</a>
    <div class="fecha_elemento">{date}</div><p>Anuncio municipal de empleo público.</p></div></li></ul>'''


class AlanisAdapterTests(unittest.TestCase):
    def test_board_parser_keeps_employment_notice_and_documented_dates(self):
        html = board_page([(822, "Empleo", "Convocatoria de empleo EXPEDIENTE 2025/SOC_01/000004", "Alcaldía", "29/10/2025 09:46:40", "31/12/2026")], page=2)
        rows = parse_board_page(html, MUNICIPAL_BOARD)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["categoria_original"], "Empleo")
        self.assertEqual(row["fecha_publicacion"], "2025-10-29")
        self.assertEqual(row["fecha_fin"], "2026-12-31")
        self.assertEqual(row["referencia"], "822")
        self.assertEqual(row["expediente"], "2025/SOC_01/000004")
        self.assertTrue(row["adjuntos"][0]["url"].startswith("https://sede.alanis.es/"))

    def test_bandos_parser_captures_non_urbanism_notice(self):
        rows, next_pages, shown_end, total = parse_bandos_page(
            bandos_page(), "https://www.alanis.es/municipio/noticias_0001/"
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria_original"], "Bandos")
        self.assertEqual(rows[0]["titulo"], "Bando: Aviso de empleo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-05-02")
        self.assertEqual(next_pages, [])
        self.assertEqual((shown_end, total), (1, 1))

    def test_standalone_municipal_publication_does_not_mislabel_agreement_date(self):
        html = '''<div class="contenedor-cuerpo">Con fecha 26 de marzo de 2025 se aprobó inicialmente
        por el Pleno el inventario de los caminos públicos.<div class="bloqueContenido">
        <h3 class="tituloBloqueContenido">Acuerdo Plenario</h3><a href="/docs/acuerdo.pdf">Accede</a></div></div>'''
        rows = parse_municipal_publication(html, "https://www.alanis.es/municipio/tablon-de-anuncios/")
        self.assertIsNone(rows[0]["fecha_publicacion"])
        self.assertEqual(rows[0]["fecha_acuerdo"], "2025-03-26")
        self.assertEqual(rows[0]["adjuntos"][0]["titulo"], "Acuerdo Plenario")

    def test_live_reader_walks_all_board_pages_and_deduplicates_mirrors(self):
        first = board_page([(100, "Bandos", "Aprobación presupuestaria", "Alcaldía", "01/04/2026 10:00:00", "30/04/2026")], page=1)
        second = board_page([(101, "Empleo", "Bolsa de empleo", "Empleo", "02/04/2026 11:00:00", "30/04/2026")], page=2)
        detail = '<article><p>Texto completo del bando.</p><a href="/docs/aviso.pdf">Bando Aviso de empleo</a></article>'
        bandos = bandos_page()
        responses = {}
        for root in (MUNICIPAL_BOARD, OFFICIAL_MIRROR):
            host = urlparse(root).netloc
            responses[root] = first.replace("/tablon-1.0/servlet/", f"https://{host}/tablon-1.0/servlet/")
            page2 = f"https://{host}/tablon-1.0/do/anuncio/listado?d-16544-p=2&ine=41002"
            responses[page2] = second.replace("/tablon-1.0/servlet/", f"https://{host}/tablon-1.0/servlet/")
        responses[BANDO_LISTS[0]] = bandos
        responses[BANDO_LISTS[1]] = bandos
        detail_url = "https://www.alanis.es/municipio/noticias/Bando-Aviso-de-empleo/"
        responses[detail_url] = detail
        responses[ROAD_INVENTORY_PAGE] = '''<div class="contenedor-cuerpo">Inventario de los caminos públicos.
        Con fecha 26 de marzo de 2025 se aprobó inicialmente el inventario.<div class="bloqueContenido">
        <h3>Acuerdo Plenario</h3><a href="/docs/acuerdo.pdf">Accede</a></div></div>'''

        class FakeAdapter(AlanisAyuntamientoAdapter):
            def _get(self, url):
                if url not in responses:
                    raise AssertionError(f"Unexpected URL: {url}")
                self._capture.append({"url": url, "status": 200, "bytes": len(responses[url])})
                return responses[url], url

        with tempfile.TemporaryDirectory() as temp_dir:
            adapter = FakeAdapter("alanis", {"evidence_dir": temp_dir})
            result = adapter.read_anuncios(MUNICIPAL_BOARD)
            ids = {row["id"] for row in result.anuncios}
            self.assertEqual(len(result.anuncios), 4)
            self.assertFalse(result.truncated)
            self.assertEqual(result.clicks, 2)  # one page-two request per official board mirror
            employment = next(row for row in result.anuncios if row["titulo"] == "Bolsa de empleo")
            self.assertEqual(employment["categoria_original"], "Empleo")
            bando = next(row for row in result.anuncios if row["fuente"] == "bandos_alanis")
            self.assertTrue(any(link["url"].endswith("aviso.pdf") for link in bando["adjuntos"]))
            self.assertIsNone(next(row for row in result.anuncios if row["id"] == "alanis-municipal-inventario-caminos")["fecha_publicacion"])
            self.assertEqual(len([item for item in ids if item.startswith("alanis-tablon-")]), 2)
            self.assertTrue((Path(temp_dir) / "alanis-capture.json").exists())


if __name__ == "__main__":
    unittest.main()
