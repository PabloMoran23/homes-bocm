from __future__ import annotations

import unittest

from municipio.adapters.feria import (
    parse_municipal_bop_detail,
    parse_municipal_bop_page,
    parse_sitex_planning,
    read_sources,
)
from municipio.gestiona_board import BoardResult


def archive_page(entries: list[tuple[int, str]], *, disabled_next: bool = False) -> str:
    rows = "".join(
        f'<li><a href="ver.php?pag={doc_id}">{title}</a></li>'
        for doc_id, title in entries
    )
    disabled = ' class="disabled"' if disabled_next else ""
    return (f'<html><body><h2>Tablón de Anuncios</h2><ul>{rows}</ul>'
            f'<nav aria-label="paginacion"><ul><li{disabled}><a>Siguientes</a></li></ul></nav></body></html>')


class FeriaAdapterTests(unittest.TestCase):
    def test_reads_all_archive_pages_including_non_urbanism_notices(self):
        pages = {
            "https://feria.es/tablon.php?ini=0": archive_page([
                (101, "02-12-2026 . BANDO MUNICIPAL: HORARIO DE CIRCULACIÓN"),
            ]),
            "https://feria.es/tablon.php?ini=10": archive_page([
                (102, "03-12-2026 . LISTA DEFINITIVA DE AUXILIAR ADMINISTRATIVO"),
            ]),
            "https://feria.es/tablon.php?ini=20": archive_page([], disabled_next=True),
            "https://feria.es/ver.php?pag=101": "<html><body><h3>BANDO MUNICIPAL: HORARIO DE CIRCULACIÓN</h3><p>Información municipal.</p></body></html>",
            "https://feria.es/ver.php?pag=102": "<html><body><h3>LISTA DEFINITIVA DE AUXILIAR ADMINISTRATIVO</h3></body></html>",
            "https://feria.es/atomtablon.php": '<feed xmlns="http://www.w3.org/2005/Atom"></feed>',
            "https://feria.es/bop.php": "<html><h1>Anuncios del Boletín Oficial de la Provincia</h1></html>",
        }
        visited: list[str] = []

        def fetch(url: str) -> str:
            visited.append(url)
            return pages[url]

        def board_reader(url: str) -> BoardResult:
            return BoardResult(board_url=url, anuncios=[{
                "id": "gestiona-source-row", "titulo": "BANDO MUNICIPAL HORARIO DE CIRCULACION",
                "fecha_publicacion": "2026-12-02", "categoria": "Anuncios",
                "procedimiento": "Procedimiento Genérico", "url": "https://feria.sedelectronica.es/preview-document/test",
            }], clicks=0, truncated=False)

        result = read_sources("https://feria.es/tablon.php?ini=0", fetch=fetch, board_reader=board_reader)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-02")
        self.assertIn("BANDO MUNICIPAL", result.anuncios[0]["titulo"])
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["fuentes_alternativas"][0]["categoria"], "Anuncios")
        self.assertIn("https://feria.es/tablon.php?ini=10", visited)
        self.assertEqual(len([url for url in visited if "feria.es/tablon.php?ini=" in url]), 3)

    def test_parses_verified_sitex_planning_record_and_dates(self):
        fixture = """<table><tr><th>Figura urbanística</th><td>Mod. nº 2 NNSS</td></tr>
        <tr><th>Ámbito territorial</th><td>Feria 74</td></tr><tr><th>Estado</th><td>Vigente</td></tr>
        </table><table><tr><th>Referencia</th><td>NNSS.M-002</td></table>
        <table id="tablaCalificacionplaneamientostramit"><tr><th>Fecha</th><th>Trámite</th></tr>
        <tr><td>16/07/2005</td><td>Publicación en DOE de la aprobación definitiva</td></tr></table>"""
        rows = parse_sitex_planning(fixture)
        self.assertEqual(rows[0]["codigo_ine"], "06049")
        self.assertEqual(rows[0]["tramites"][0]["fecha"], "2005-07-16")

    def test_parses_dedicated_municipal_bop_list_and_article(self):
        listing = """<html><h1>Anuncios del Boletín Oficial de la Provincia</h1><ul>
        <li>13-11-26 <a href="https://www.dip-badajoz.es/bop/ventana_anuncio.php?id_anuncio=165232&amp;FechaSolicitada=202611130000">[4498/2026] Delegación de competencias del Pleno</a></li>
        </ul></html>"""
        rows = parse_municipal_bop_page(listing)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-13")
        self.assertEqual(rows[0]["expediente"], "4498/2026")
        article = """<html><p class="nivel1">Administración Local</p>
        <p class="nivel2">Ayuntamientos</p><p class="nivel3">Ayuntamiento de Feria</p>
        <p>Texto oficial del acuerdo publicado.</p></html>"""
        parsed = parse_municipal_bop_detail(article, rows[0])
        self.assertEqual(parsed["categoria"], "Administración Local / Ayuntamientos / Ayuntamiento de Feria")
        self.assertIn("Texto oficial", parsed["descripcion"])


if __name__ == "__main__":
    unittest.main()
