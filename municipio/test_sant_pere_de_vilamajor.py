import unittest

from municipio.adapters.sant_pere_de_vilamajor import (
    BOARD_URL,
    SantPereDeVilamajorAyuntamientoAdapter,
    _ajax_rows,
    parse_board_page,
    parse_exposure_index,
)


def _row(doc_id, title, expediente, procedure, category, description, day):
    return f'''<tr>
      <td class="class_name"><a href="https://vilamajor.eadministracio.cat/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode">{expediente}</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{description}</td>
      <td class="class_dateFrom">{day}</td>
    </tr>'''


def _page(row, action=None):
    button = (f'<div class="more_results" id="more"><button onclick="wicketAjaxGet(\'{action}\')">Més</button></div>'
              if action else '')
    return f'<table>{row}</table>{button}'


class SantPereDeVilamajorAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_original_metadata_and_iso_date(self):
        markup = _page(_row(
            "11111111-1111-4111-8111-111111111111",
            "Convocatòria de personal administratiu",
            "2570/2026",
            "Seleccions de Personal i Provisions de Llocs de treball",
            "Anuncis",
            "Resultat del procés selectiu",
            "02/12/2026",
        ))
        [notice] = parse_board_page(markup)
        self.assertIn("Convocatòria", notice["titulo"])
        self.assertEqual("2570/2026", notice["expediente"])
        self.assertEqual("Seleccions de Personal i Provisions de Llocs de treball", notice["procedimiento"])
        self.assertEqual("Anuncis", notice["categoria"])
        self.assertEqual("2026-12-02", notice["fecha_publicacion"])
        self.assertTrue(notice["url"].startswith("https://"))

    def test_all_wicket_pages_are_followed_and_deduplicated(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = _page(_row(first_id, "Aprovació inicial pressupost", "1/2026", "Pressupost", "Pressupost", "Acord", "01/12/2026"), "?x=page-two")
        ajax = f'''<?xml version="1.0"?><ajax-response>
          <component id="row2"><![CDATA[{_row(second_id, "Oferta de feina de brigada", "2/2026", "Personal", "Anuncis", "Procés selectiu", "03/12/2026")}]]></component>
          <component id="more"><![CDATA[<div class="more_results" id="more"></div>]]></component>
        </ajax-response>'''
        calls = []

        def fake_fetch(url, is_ajax):
            calls.append((url, is_ajax))
            return ajax if is_ajax else first

        adapter = SantPereDeVilamajorAyuntamientoAdapter("sant-pere-de-vilamajor")
        result = adapter._read_board(BOARD_URL, fetch=fake_fetch)
        self.assertEqual(1, result.clicks)
        self.assertFalse(result.truncated)
        self.assertEqual(2, len(result.anuncios))
        self.assertEqual(2, len(calls))
        self.assertEqual("2026-12-03", result.anuncios[1]["fecha_publicacion"])

    def test_municipal_public_exposure_index_is_parsed_without_invented_dates(self):
        markup = '''<div class="dinamic"><div class="subtitle">Projectes i memòries en exposició pública</div></div>
        <div><ul class="widgetMenu"><li><a href="/ajuntament/anuncis-edictes/pla-de-prova">Pla de prova</a></li></ul></div>'''
        [notice] = parse_exposure_index(markup)
        self.assertEqual("Pla de prova", notice["titulo"])
        self.assertEqual("https://www.vilamajor.cat/ajuntament/anuncis-edictes/pla-de-prova", notice["url"])
        self.assertNotIn("fecha_publicacion", notice)

    def test_ajax_rows_extracts_page_records(self):
        doc_id = "33333333-3333-4333-8333-333333333333"
        xml = f'<ajax-response><component id="row"><![CDATA[{_row(doc_id, "Anunci", "3/2026", "General", "Altres", "Text", "04/12/2026")}]]></component></ajax-response>'
        rows, next_page = _ajax_rows(xml)
        self.assertEqual(1, len(rows))
        self.assertIsNone(next_page)


if __name__ == "__main__":
    unittest.main()
