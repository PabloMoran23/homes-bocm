import unittest
from unittest.mock import patch

from municipio.adapters.pazos_de_borben import PazosDeBorbenAdapter


def row(doc_id, title, expediente, published):
    return f'''<tr>
      <td class="class_name"><a href="https://pazosdeborben.sedelectronica.gal/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode">{expediente}</td>
      <td class="class_folderName">Emprego público</td>
      <td class="class_boardCategory">Anuncios</td>
      <td class="class_description">Descrición {title}</td>
      <td class="class_dateFrom">{published}</td>
    </tr>'''


class PazosDeBorbenTests(unittest.TestCase):
    def test_parse_non_urban_notice_and_original_metadata(self):
        markup = row('11111111-1111-4111-8111-111111111111', 'Selección de persoal', '12/2026', '02/12/2026')
        parsed = PazosDeBorbenAdapter._rows(markup, 'https://pazosdeborben.sedelectronica.gal/board')
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]['categoria'], 'Anuncios')
        self.assertEqual(parsed[0]['procedimiento'], 'Emprego público')
        self.assertEqual(parsed[0]['fecha_publicacion'], '2026-12-02')
        self.assertIn('preview-document/', parsed[0]['url'])

    def test_reads_more_pages_and_deduplicates(self):
        first = row('11111111-1111-4111-8111-111111111111', 'Aviso municipal', '1/2026', '02/12/2026')
        second = row('22222222-2222-4222-8222-222222222222', 'Ordenanza fiscal', '2/2026', '01/12/2026')
        initial = f'''<table>{first}</table><div class="more_results"><button onclick="wicketAjaxGet('?x=next')">Máis</button></div>'''
        ajax = f'''<ajax-response><component id="table"><![CDATA[{second}]]></component><component id="more"><![CDATA[<div></div>]]></component></ajax-response>'''

        class FakeResponse:
            def __init__(self, text):
                self.text = text
            def raise_for_status(self):
                pass

        class FakeSession:
            def get(self, url, **kwargs):
                return FakeResponse(initial if url.endswith('/board') else ajax)

        with patch('municipio.adapters.pazos_de_borben.requests.Session', return_value=FakeSession()):
            result = PazosDeBorbenAdapter('pazos-de-borben').read_anuncios('https://pazosdeborben.sedelectronica.gal/board')
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == '__main__':
    unittest.main()
