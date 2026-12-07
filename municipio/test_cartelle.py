import unittest

from municipio.adapters.cartelle import (
    BANDOS_URL,
    BOARD_URL,
    EIDOLOCAL_URL,
    CartelleAyuntamientoAdapter,
    parse_bandos_page,
    parse_eidolocal_board,
    parse_notice_board,
)


BOARD_FIXTURE = '''
<table class="table AdvertisementBoardListPanel">
<tr><td class="class_name"><a href="https://cartelle.sedelectronica.gal/preview-document/12345678-1234-1234-1234-123456789abc">Bando forestal</a></td>
<td class="class_folderCode">45/2026</td><td class="class_folderName">Procedemento Xenérico</td>
<td class="class_boardCategory">Bandos</td><td class="class_description">Prevención de incendios</td>
<td class="class_dateFrom">02/12/2026</td></tr></table>'''

ARCHIVE_PAGE_1 = '''
<article id="post-10"><h2><span class="date">31 Jul</span><a href="https://www.concellocartelle.es/cc/es/bando-municipal/">Bando municipal</a></h2>
<div class="post_info"><a rel="category tag" href="/cc/es/category/bandos/">Bandos</a></div>
<p class="post_excerpt">Prevención de incendios no monte</p></article>
<div class="pagination"><a href="https://www.concellocartelle.es/cc/es/category/bandos/page/2/">2</a></div>'''
ARCHIVE_PAGE_2 = '''
<article id="post-11"><h2><a href="https://www.concellocartelle.es/cc/es/axuda-emprego/">Axuda para emprego</a></h2>
<div class="post_info"><a rel="category tag" href="/cc/es/category/bandos/">Bandos</a></div>
<p class="post_excerpt">Convocatoria de axuda ao emprego</p></article>'''
EIDOLOCAL_FIXTURE = '''
<div class="anuncio-tablon" id="Anuncio43064">
<div class="tituloTablaNoticia">Adhesión ao convenio (25/03/2026)</div>
<div class="cursivaNoticia Allw">Novo Servizo de eAdministración</div>
<div class="descripcion-anuncio">A entidade adheriuse ao convenio</div></div>'''


class CartelleNoticeTests(unittest.TestCase):
    def test_board_keeps_non_urbanism_notice_and_original_metadata(self):
        rows = parse_notice_board(BOARD_FIXTURE, BOARD_URL)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["titulo"], "Bando forestal")
        self.assertEqual(row["categoria"], "Bandos")
        self.assertEqual(row["procedimiento"], "Procedemento Xenérico")
        self.assertEqual(row["expediente"], "45/2026")
        self.assertEqual(row["fecha_publicacion"], "2026-12-02")
        self.assertEqual(row["descripcion"], "Prevención de incendios")

    def test_archive_pagination_returns_union_without_subject_filter(self):
        pages = {
            BOARD_URL: BOARD_FIXTURE,
            EIDOLOCAL_URL: EIDOLOCAL_FIXTURE,
            BANDOS_URL: ARCHIVE_PAGE_1,
            BANDOS_URL + "page/2/": ARCHIVE_PAGE_2,
            "https://www.concellocartelle.es/cc/es/bando-municipal/": ARCHIVE_PAGE_1,
            "https://www.concellocartelle.es/cc/es/axuda-emprego/": ARCHIVE_PAGE_2,
        }
        adapter = CartelleAyuntamientoAdapter("cartelle")
        result = adapter.read_anuncios(BOARD_URL, fetch=pages.__getitem__)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 4)
        self.assertEqual(
            {row["titulo"] for row in result.anuncios},
            {"Bando forestal", "Adhesión ao convenio (25/03/2026)", "Bando municipal", "Axuda para emprego"},
        )

    def test_eidolocal_explicit_date_and_original_metadata(self):
        row = parse_eidolocal_board(EIDOLOCAL_FIXTURE)[0]
        self.assertEqual(row["fecha_publicacion"], "2026-03-25")
        self.assertEqual(row["categoria"], "Taboleiro de anuncios")
        self.assertEqual(row["procedimiento"], "Novo Servizo de eAdministración")

    def test_failed_archive_page_keeps_rows_and_marks_truncated(self):
        pages = {
            BOARD_URL: BOARD_FIXTURE,
            EIDOLOCAL_URL: EIDOLOCAL_FIXTURE,
            BANDOS_URL: ARCHIVE_PAGE_1,
        }

        def fetch(url):
            if url not in pages:
                raise OSError("temporary page failure")
            return pages[url]

        result = CartelleAyuntamientoAdapter("cartelle").read_anuncios(BOARD_URL, fetch=fetch)
        self.assertTrue(result.truncated)
        self.assertEqual(len(result.anuncios), 3)

    def test_archive_card_does_not_invent_year(self):
        rows, _ = parse_bandos_page(ARCHIVE_PAGE_1, BANDOS_URL)
        self.assertNotIn("fecha_publicacion", rows[0])


if __name__ == "__main__":
    unittest.main()
