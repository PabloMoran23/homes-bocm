import unittest
from unittest.mock import patch

from municipio.adapters.alcalali import AlcalaliAyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board
from types import SimpleNamespace


class AlcalaliAdapterTests(unittest.TestCase):
    def test_shared_reader_visits_each_board_page(self):
        def row(doc_id, title):
            return (f'<tr><td class="class_name">{title}</td>'
                    f'<td class="class_folderCode">EXP-1</td>'
                    f'<a href="/preview-document/{doc_id}"></a></tr>')

        first = ('<div class="AdvertisementBoardListPanel"><table>'
                 + row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo")
                 + '</table><a class="more_results" onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a></div>')
        second = ('<table>' + row("00000000-0000-0000-0000-000000000002", "Bando de fiestas") + '</table>')
        requests_seen = []

        def fetch(request):
            requests_seen.append(request.full_url)
            return first if len(requests_seen) == 1 else second

        result = read_board("https://alcalali.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(2, len(result.anuncios))
        self.assertEqual(1, result.clicks)
        self.assertFalse(result.truncated)
        self.assertEqual("https://alcalali.sedelectronica.es/next-page", requests_seen[1])

    def test_reads_shared_gestiona_board_without_filtering_categories(self):
        rows = [
            {"id": "notice-employment", "titulo": "Convocatoria de empleo", "categoria": "Empleo"},
            {"id": "notice-planning", "titulo": "Exposición de planeamiento", "categoria": "Urbanismo"},
        ]
        result = BoardResult("https://alcalali.sedelectronica.es/board/", rows, 2, False)
        adapter = AlcalaliAyuntamientoAdapter("alcalali")
        archive = '<main><article><div class="entry-content"><p>Documentos expuestos a información pública</p><a href="https://transparenciaalcalali.diputacionalicante.es/wp-content/uploads/2026/10/edicto.pdf">Anuncio exposición pública</a></div></article></main>'
        response = SimpleNamespace(text=archive, url="https://transparenciaalcalali.diputacionalicante.es/informacion-de-relevancia-juridica/documentos-expuestos-a-informacion-publica/")
        response.raise_for_status = lambda: None
        with patch("municipio.adapters.alcalali.read_board", return_value=result) as reader, patch("municipio.adapters.alcalali.requests.get", return_value=response):
            capture = adapter.read_anuncios("https://alcalali.sedelectronica.es/board/")
        reader.assert_called_once_with("https://alcalali.sedelectronica.es/board/")
        self.assertEqual(3, len(capture.anuncios))
        self.assertIn("notice-employment", [r["id"] for r in capture.anuncios])
        self.assertEqual(2, capture.clicks)  # two continuation requests in the shared reader
        self.assertFalse(capture.truncated)

    def test_archive_parser_keeps_non_urbanism_notice_and_explicit_date(self):
        page = '''<article><div class="entry-content">
        Documentos expuestos a información pública
        <a href="/wp-content/uploads/2026/11/anuncio.pdf">Anuncio apertura plazo convocatoria en BOP Alicante nº 209 de 3 de noviembre de 2026</a>
        </div></article>'''
        rows = AlcalaliAyuntamientoAdapter.parse_exposed_archive(
            page,
            "https://transparenciaalcalali.diputacionalicante.es/informacion-de-relevancia-juridica/documentos-expuestos-a-informacion-publica/",
        )
        self.assertEqual(1, len(rows))
        self.assertEqual("2026-11-03", rows[0]["fecha_publicacion"])
        self.assertEqual("https://transparenciaalcalali.diputacionalicante.es/wp-content/uploads/2026/11/anuncio.pdf", rows[0]["url"])
        self.assertEqual("Documentos expuestos a información pública", rows[0]["categoria"])

    def test_archive_uses_detail_link_as_attachment_not_a_new_notice(self):
        page = '''<article><div class="entry-content">Documentos expuestos a información pública
        <a href="https://transparenciaalcalali.diputacionalicante.es/wp-content/uploads/2026/09/edict.pdf">Anuncio exposición pública en BOP Alicante núm 182 de 24 de septiembre de 2026</a>
        <a href="https://transparenciaalcalali.diputacionalicante.es/wp-content/uploads/2026/09/pliego.pdf">Ver documentación</a>
        </div></article>'''
        rows = AlcalaliAyuntamientoAdapter.parse_exposed_archive(page)
        self.assertEqual(1, len(rows))
        self.assertEqual(2, len(rows[0]["adjuntos"]))

    def test_keeps_pagination_gap_signal(self):
        result = BoardResult("https://alcalali.sedelectronica.es/board/", [{"id": "one"}], 60, True)
        adapter = AlcalaliAyuntamientoAdapter("alcalali")
        response = SimpleNamespace(text='<div class="entry-content">Documentos expuestos a información pública <a href="https://transparenciaalcalali.diputacionalicante.es/wp-content/uploads/2026/notice.pdf">Aviso</a></div>', url="https://transparenciaalcalali.diputacionalicante.es/informacion-de-relevancia-juridica/documentos-expuestos-a-informacion-publica/")
        response.raise_for_status = lambda: None
        with patch("municipio.adapters.alcalali.read_board", return_value=result), patch("municipio.adapters.alcalali.requests.get", return_value=response):
            capture = adapter.read_anuncios(result.board_url)
        self.assertTrue(capture.truncated)


if __name__ == "__main__":
    unittest.main()
