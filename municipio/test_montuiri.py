import unittest
from unittest.mock import patch

from municipio.adapters.montuiri import (
    ARCHIVE_URL,
    MontuiriAyuntamientoAdapter,
    parse_archive_page,
    parse_planning_record,
)
from municipio.gestiona_board import BoardResult


def archive_page(rows, next_url=None):
    next_link = f'<a href="{next_url}">Pàgina següent chevron_right</a>' if next_url else ""
    return "<html><div class='view-content'>" + "".join(
        f"<div class='views-row'><a href='/ca/noticies/{slug}'>calendar_today {day} {title}</a><p>{desc}</p></div>"
        for slug, day, title, desc in rows
    ) + next_link + "</div></html>"


class MontuiriAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_parsed(self):
        html = archive_page([
            ("convocatoria-subvencions", "12/11/2026", "Convocatòria de subvencions culturals",
             "Ajuts a entitats locals.")
        ])
        rows, next_page = parse_archive_page(html, ARCHIVE_URL)
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertIn("subvencions", rows[0]["titulo"].lower())
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-12")
        self.assertEqual(rows[0]["categoria"], "Tauler d'anuncis")
        self.assertTrue(rows[0]["url"].startswith("https://ajmontuiri.net/ca/noticies/"))

    def test_archive_card_preserves_heading_and_summary_separately(self):
        html = """<div class='views-row'><a href='/ca/noticies/acta'>
            <div>calendar_today 02/12/2026</div><h3>Acta del ple</h3>
            <p>Publicació de l'acta aprovada.</p></a></div>"""
        rows, _ = parse_archive_page(html, ARCHIVE_URL)
        self.assertEqual(rows[0]["titulo"], "Acta del ple")
        self.assertEqual(rows[0]["descripcion"], "Publicació de l'acta aprovada.")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")

    def test_archive_pagination_is_followed_and_union_returned(self):
        next_url = "https://ajmontuiri.net/ca/sections/tauler-danuncis?field_section_target_id=272&page=1"
        pages = {
            ARCHIVE_URL: archive_page([("subvencions", "12/11/2026", "Convocatòria de subvencions", "Ajuts.")], next_url),
            next_url: archive_page([("ple", "10/11/2026", "Convocatòria del ple", "Sessió ordinària.")]),
        }
        details = {
            "https://ajmontuiri.net/ca/noticies/subvencions": "<article><h1>Convocatòria de subvencions</h1><div class='prose'>Ajuts a entitats.<a href='/sites/files/bases.pdf'>Bases</a></div></article>",
            "https://ajmontuiri.net/ca/noticies/ple": "<article><h1>Convocatòria del ple</h1><div class='prose'>Sessió ordinària.</div></article>",
        }
        adapter = MontuiriAyuntamientoAdapter("montuiri", {"request_delay_s": 0}, "https://ajmontuiri.net")
        with patch("municipio.adapters.montuiri.read_board", return_value=BoardResult(
                board_url="https://montuiri.eadministracio.cat/board/", anuncios=[], clicks=0, truncated=False)), \
             patch.object(adapter, "_get", side_effect=lambda url: pages[url] if url in pages else details[url]):
            result = adapter.read_anuncios("https://montuiri.eadministracio.cat/board/")
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertTrue(any("Convocatòria del ple" in item["titulo"] for item in result.anuncios))
        subvencion = next(item for item in result.anuncios if "subvencions" in item["titulo"].lower())
        self.assertEqual(subvencion["adjuntos"][0]["url"], "https://ajmontuiri.net/sites/files/bases.pdf")

    def test_verified_planning_record_has_explicit_date_and_documents(self):
        html = """<article><h1>Aprovació inicial del Pla General de Montuïri</h1>
            <div class='flex'>calendar_today 04/08/2025</div>
            <div class='prose'>Documentació del pla.
            <a href='https://ajmontuiri.net/sites/files/normativa.pdf'>Normativa</a></div></article>"""
        record = parse_planning_record(html)
        self.assertEqual(record["codigo_ine"], "07038")
        self.assertEqual(record["fecha_publicacion"], "2025-08-04")
        self.assertEqual(record["fase"], "aprobación inicial")
        self.assertEqual(record["documentos"][0]["url"], "https://ajmontuiri.net/sites/files/normativa.pdf")

    def test_planning_documents_outside_prose_are_retained(self):
        html = """<article><h1>Aprovació inicial del Pla General de Montuïri</h1>
            <div>04/08/2025</div><div class='prose'>Documentació.</div>
            <div class='field--name-field-documents'><a href='/sites/files/pla.pdf'>Descarregar</a></div>
            </article>"""
        record = parse_planning_record(html)
        self.assertEqual(record["documentos"], [{
            "titulo": "Descarregar", "url": "https://ajmontuiri.net/sites/files/pla.pdf"
        }])


if __name__ == "__main__":
    unittest.main()
