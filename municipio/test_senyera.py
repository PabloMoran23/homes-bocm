from __future__ import annotations

import unittest

from municipio.adapters.senyera import parse_instrument_directories, read_planning_inventory
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://senyera.sedelectronica.es/board/"


def row(doc_id: str, title: str, expediente: str, date: str) -> str:
    return f'''
    <tr>
      <td class="class_name"><a href="https://senyera.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">{expediente}</td>
      <td class="class_folderName">Borsa de treball</td>
      <td class="class_boardCategory">Anuncis</td>
      <td class="class_description">Convocatòria pública</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class SenyeraBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata_and_iso_date(self) -> None:
        source_row = row(
            "11111111-1111-4111-8111-111111111111",
            "Convocatòria de borsa de treball de peó",
            "12/2026",
            "14/08/2026",
        )
        records = parse_rows(source_row, BOARD)
        self.assertEqual(len(records), 1)
        notice = records[0]
        self.assertEqual(notice["titulo"], "Convocatòria de borsa de treball de peó")
        self.assertEqual(notice["procedimiento"], "Borsa de treball")
        self.assertEqual(notice["categoria"], "Anuncis")
        self.assertEqual(notice["expediente"], "12/2026")
        self.assertEqual(notice["fecha_publicacion"], "2026-08-14")
        self.assertEqual(
            notice["url"],
            "https://senyera.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111",
        )

    def test_reader_follows_all_exposed_pages_and_deduplicates(self) -> None:
        first = row("11111111-1111-4111-8111-111111111111", "Oferta laboral", "1/2026", "14/08/2026")
        second = row("22222222-2222-4222-8222-222222222222", "Bando de fiestas", "2/2026", "15/08/2026")
        initial = f'''<table>{first}</table>
          <a class="more_results" onclick="wicketAjaxGet('/next',null)">Mostrar más</a>'''
        page_two = f'<ajax-response><component id="page"><![CDATA[{second}]]></component></ajax-response>'
        requested: list[str] = []

        def fake_fetch(request):
            requested.append(request.full_url)
            return initial if len(requested) == 1 else page_two

        result = read_board(BOARD, delay_s=0, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(requested, [BOARD, "https://senyera.sedelectronica.es/next"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Oferta laboral", "Bando de fiestas"])

    def test_official_planning_archive_inventory_has_stable_ids_and_no_inferred_dates(self) -> None:
        root = '''<a href="1%20P.%20GENERAL/">1 P. GENERAL/</a>
                  <a href="2%20P.%20DIFERIDO/">2 P. DIFERIDO/</a>'''
        general = '<a href="46227-1000%20NNSS%201988-0371/">46227-1000 NNSS 1988-0371/</a>'
        deferred = '<a href="46227-0010%20HOMOPP%20APU1%201997-0386/">46227-0010 HOMOPP APU1 1997-0386/</a>'
        files = '<a href="normas.pdf">Normas urbanísticas</a>'
        responses = {
            "https://mediambient.gva.es/auto/urbanismo/reg-planeamiento/4%20VALENCIA/46227%20SENYERA/": root,
            "https://mediambient.gva.es/auto/urbanismo/reg-planeamiento/4%20VALENCIA/46227%20SENYERA/1%20P.%20GENERAL/": general,
            "https://mediambient.gva.es/auto/urbanismo/reg-planeamiento/4%20VALENCIA/46227%20SENYERA/2%20P.%20DIFERIDO/": deferred,
            "https://mediambient.gva.es/auto/urbanismo/reg-planeamiento/4%20VALENCIA/46227%20SENYERA/1%20P.%20GENERAL/46227-1000%20NNSS%201988-0371/": '<a href="docs/">Documents/</a>',
            "https://mediambient.gva.es/auto/urbanismo/reg-planeamiento/4%20VALENCIA/46227%20SENYERA/2%20P.%20DIFERIDO/46227-0010%20HOMOPP%20APU1%201997-0386/": '<a href="docs/">Documents/</a>',
        }
        responses.update({key + "docs/": files for key in list(responses) if key.endswith("0371/") or key.endswith("0386/")})
        records = read_planning_inventory(fetch=lambda url: responses[url])
        self.assertEqual(len(records), 2)
        self.assertEqual(len({record["id"] for record in records}), 2)
        self.assertTrue(all("fecha" not in record and "fecha_publicacion" not in record for record in records))
        self.assertEqual(records[0]["documentos"][0]["url"].rsplit("/", 1)[-1], "normas.pdf")
        self.assertEqual(records[0]["lat"], None)

    def test_directory_parser_ignores_parent_and_non_instrument_links(self) -> None:
        base = "https://mediambient.gva.es/auto/urbanismo/reg-planeamiento/4%20VALENCIA/46227%20SENYERA/"
        parsed = parse_instrument_directories({
            "1 P. GENERAL": (
                '<a href="../">Parent</a><a href="readme.pdf">Readme</a>'
                '<a href="46227-1000%20NNSS%201988-0371/">46227-1000 NNSS 1988-0371/</a>',
                base + "1%20P.%20GENERAL/",
            ),
            "2 P. DIFERIDO": ('<a href="otra-cosa/">otra-cosa/</a>', base + "2%20P.%20DIFERIDO/"),
        })
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["registro_id"], "46227-1000")
        self.assertEqual(parsed[0]["titulo"], "NNSS 1988-0371")


if __name__ == "__main__":
    unittest.main()
