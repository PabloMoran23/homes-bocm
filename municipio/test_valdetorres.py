from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.valdetorres import (
    BOARD_URL,
    BOP_LIST_URL,
    LEGACY_DETAIL_URL,
    MUNICIPAL_LIST_URL,
    ValdetorresAyuntamientoAdapter,
    _merge_union,
    enrich_bop_detail,
    parse_legacy_detail,
    parse_bop_archive,
    parse_employment_list,
    parse_legacy_atom,
    parse_municipal_archive,
)
from municipio.gestiona_board import BoardResult


class ValdetorresParserTests(unittest.TestCase):
    def setUp(self):
        self.adapter = ValdetorresAyuntamientoAdapter("valdetorres", {})

    def test_municipal_archive_keeps_non_urbanism_notice_and_date(self):
        page = '''<html><section>
          <div>Documento | Fecha de Alta: 12/03/2026
            <a href="./documentos/20260312120000.pdf">Taller de lectura</a>
            Descripción: Actividad cultural municipal
          </div>
          <div>Documento | Fecha de Alta: 24/03/2026
            <a href="./documentos/20260324101313.pdf">Estudio de detalle</a>
            Descripción: Estudio de detalle
          </div>
          <div class="gallery-carousel"><a href="./documentos/photo.jpg">Fiesta</a></div>
        </section></html>'''
        rows = parse_municipal_archive(page)
        self.assertEqual(len(rows), 2)
        notice = next(row for row in rows if row["titulo"] == "Taller de lectura")
        self.assertEqual(notice["fecha_publicacion"], "2026-03-12")
        self.assertEqual(notice["descripcion"], "Actividad cultural municipal")
        self.assertEqual(notice["url_documento"], "https://valdetorres.es/documentos/20260312120000.pdf")

    def test_legacy_board_image_notice_is_kept_with_explicit_date(self):
        page = '''<div><div style="padding-top:10px"><span>Imagen| <strong>Fecha de Alta:</strong> 04/10/2024</span>
          <a href="./documentos/20241004130602.jpg">Curso CANVA</a>
          <span><strong>Descripción:</strong> Curso CANVA</span></div></div>'''
        rows = parse_legacy_detail(page, LEGACY_DETAIL_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["tipo_publicacion"], "Imagen")
        self.assertEqual(rows[0]["fecha_publicacion"], "2024-10-04")
        self.assertTrue(rows[0]["url_documento"].endswith("20241004130602.jpg"))

    def test_atom_update_timestamp_is_not_publication_date(self):
        feed = '''<feed xmlns="http://www.w3.org/2005/Atom"><entry>
          <id>tag:dip-badajoz.es,2023-06-02:121</id>
          <title>BANDOS, ANUNCIOS Y RESOLUCIONES DE ALCALDIA</title>
          <updated>2023-06-21T22:00:00Z</updated>
        </entry></feed>'''
        rows = parse_legacy_atom(feed)
        self.assertEqual(len(rows), 1)
        self.assertIsNone(rows[0]["fecha_publicacion"])
        self.assertEqual(rows[0]["fecha_actualizacion"], "2023-06-21")

    def test_empty_official_employment_page_is_valid_and_markup_guarded(self):
        self.assertEqual(parse_employment_list('<div id="titulo">OFERTA LABORAL</div>'), [])
        with self.assertRaises(ValueError):
            parse_employment_list('<div id="titulo">Página no reconocida</div>')

    def test_bop_list_parses_article_number_and_explicit_date(self):
        page = '''<ul><li>06-11-26 <a title="[4380/2026] Delegación de competencia"
            href="https://www.dip-badajoz.es/bop/ventana_anuncio.php?id_anuncio=165113&amp;FechaSolicitada=202611060000">Aviso</a></li></ul>'''
        rows = parse_bop_archive(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["numero_anuncio"], "4380/2026")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-06")

    def test_same_day_same_title_items_from_one_source_are_preserved(self):
        rows = _merge_union([[
            {"id": "one", "fuente": "web_municipal", "titulo": "Bando", "fecha_publicacion": "2026-01-02", "descripcion": "Texto", "adjuntos": [{"url": "https://valdetorres.es/1.pdf"}]},
            {"id": "two", "fuente": "web_municipal", "titulo": "Bando", "fecha_publicacion": "2026-01-02", "descripcion": "Texto", "adjuntos": [{"url": "https://valdetorres.es/2.pdf"}]},
        ]])
        self.assertEqual(len(rows), 2)

    def test_bop_detail_supplies_category_and_description(self):
        row = {"url": "https://www.dip-badajoz.es/bop/ventana_anuncio.php?id_anuncio=1"}
        page = '''<article class="bloque_anuncio"><header class="cabecera_anuncio">
          <p class="nivel1">Administración Local</p><p class="nivel2">Ayuntamientos</p>
          <p class="nivel3">Ayuntamiento de Valdetorres</p></header>
          <div class="epigrafe">Anuncio deportivo</div><div class="contenido_anuncio"><p>Convocatoria de torneo local.</p></div></article>'''
        enriched = enrich_bop_detail(row, page)
        self.assertEqual(enriched["categoria"], "Administración Local / Ayuntamientos")
        self.assertEqual(enriched["descripcion"], "Convocatoria de torneo local.")

    def test_union_keeps_paginated_board_notices_and_reads_all_official_lists(self):
        # A Gestiona board with multiple pages is represented by its shared
        # reader's combined result (two AJAX clicks, three board pages visited).
        board = BoardResult(BOARD_URL, [
            {"id": "page-1", "titulo": "Bando de fiestas", "url": "https://valdetorres.sedelectronica.es/preview-document/1"},
            {"id": "page-2", "titulo": "Anuncio de biblioteca", "url": "https://valdetorres.sedelectronica.es/preview-document/2"},
        ], clicks=2, truncated=False)
        municipal = [{"id": "web-1", "titulo": "Taller de lectura", "url": MUNICIPAL_LIST_URL}]
        bop = [{"id": "bop-1", "titulo": "Acuerdo municipal", "url": "https://www.dip-badajoz.es/bop/ventana_anuncio.php?id_anuncio=1"}]
        legacy_index = [{"id": "legacy-index", "titulo": "Index"}]
        legacy_docs = [{"id": "legacy-doc", "titulo": "Legacy document"}]
        with patch("municipio.adapters.valdetorres.read_board", return_value=board), \
             patch("municipio.adapters.valdetorres._fetch_html", side_effect=["municipal", "employment", "legacy-list", "legacy-detail", "atom", "bop", "detail"]), \
             patch("municipio.adapters.valdetorres.parse_municipal_archive", return_value=municipal), \
             patch("municipio.adapters.valdetorres.parse_employment_list", return_value=[]), \
             patch("municipio.adapters.valdetorres.parse_legacy_list", return_value=legacy_index), \
             patch("municipio.adapters.valdetorres.parse_legacy_detail", return_value=legacy_docs), \
             patch("municipio.adapters.valdetorres.parse_legacy_atom", return_value=legacy_index), \
             patch("municipio.adapters.valdetorres.parse_bop_archive", return_value=bop), \
             patch("municipio.adapters.valdetorres.enrich_bop_detail", side_effect=lambda row, page: row):
            result = self.adapter.read_anuncios(BOARD_URL)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual({row["id"] for row in result.anuncios}, {"page-1", "page-2", "web-1", "legacy-index", "legacy-doc", "bop-1"})

    def test_failed_source_marks_union_truncated(self):
        board = BoardResult(BOARD_URL, [{"id": "g1", "titulo": "Aviso", "url": BOARD_URL}], 0, False)
        with patch("municipio.adapters.valdetorres.read_board", return_value=board), \
             patch("municipio.adapters.valdetorres._fetch_html", side_effect=[OSError("offline"), "employment", "legacy-list", "legacy-detail", "atom", "bop", "detail"]), \
             patch("municipio.adapters.valdetorres.parse_employment_list", return_value=[]), \
             patch("municipio.adapters.valdetorres.parse_legacy_list", side_effect=ValueError("offline")), \
             patch("municipio.adapters.valdetorres.parse_legacy_detail", side_effect=ValueError("offline")), \
             patch("municipio.adapters.valdetorres.parse_legacy_atom", side_effect=ValueError("offline")), \
             patch("municipio.adapters.valdetorres.parse_bop_archive", return_value=[{"id": "b1", "titulo": "BOP"}]):
            result = self.adapter.read_anuncios(BOARD_URL)
        self.assertTrue(result.truncated)
        self.assertEqual({row["id"] for row in result.anuncios}, {"g1", "b1"})


if __name__ == "__main__":
    unittest.main()
