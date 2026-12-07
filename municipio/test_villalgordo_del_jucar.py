import unittest
from unittest.mock import patch

from municipio.adapters.villalgordo_del_jucar import (
    ARCHIVE,
    BOARD,
    MUNICIPAL_ANNOUNCEMENTS,
    MUNICIPAL_BANDOS,
    MUNICIPAL_NEWS,
    PAGE_SELECT,
    VillalgordoDelJucarAdapter,
    enrich_notice,
    parse_list_page,
    parse_municipal_site,
)


def listing(ids, page_count=0, selected="0"):
    rows = []
    for doc_id, title in ids:
        rows.append(
            f'<tr><td><a href="/tablondeanuncios/anuncio.aspx?id={doc_id}">ver</a></td>'
            '<td><span>03/09/2026 - 31/12/2026</span></td>'
            f'<td>{title}</td></tr>'
        )
    pager = ""
    if page_count:
        opts = "".join(
            f'<option value="{idx}"{" selected=\"selected\"" if str(idx) == selected else ""}>'
            f"Página {idx + 1} de {page_count}</option>"
            for idx in range(page_count)
        )
        pager = f'<select name="{PAGE_SELECT}">{opts}</select>'
    return '<table class="tabla">' + "".join(rows) + "</table>" + pager


class FakeResponse:
    def __init__(self, text, url):
        self.text = text
        self.url = url

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self):
        self.headers = {}
        self.posts = []

    def get(self, url, **kwargs):
        if url == BOARD:
            return FakeResponse(listing([(10, "Convocatoria de empleo público")]), url)
        if url == ARCHIVE:
            return FakeResponse(listing([(10, "Convocatoria de empleo público"), (11, "Aprobación de ordenanza")], 2), url)
        if url == MUNICIPAL_ANNOUNCEMENTS:
            return FakeResponse('<main><a href="http://villalgordodeljucar.es/wp-content/uploads/2024/03/notice.pdf">Aviso municipal</a></main>', url)
        if url == MUNICIPAL_NEWS:
            return FakeResponse("<main><ul></ul></main>", url)
        if url == MUNICIPAL_BANDOS:
            return FakeResponse("<main><p>No hay bandos publicados.</p></main>", url)
        doc_id = url.split("id=")[-1]
        return FakeResponse(f"<html>Código de anuncio: {doc_id}<p>Expuesto actualmente</p></html>", url)

    def post(self, url, data, **kwargs):
        self.posts.append((url, data[PAGE_SELECT]))
        return FakeResponse(listing([(12, "Acta de pleno")], 2, selected="1"), url)


class VillalgordoParserTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_source_dates_and_id(self):
        page = listing([(714, "Convocatoria de empleo público")])
        rows, page_values = parse_list_page(page, BOARD)
        self.assertEqual(page_values, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "sedipualba-villalgordo-02078-714")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-09-03")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-31")
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")

    def test_detail_links_only_document_attachments(self):
        record = {"url": "https://villalgordodeljucar.sedipualba.es/tablondeanuncios/anuncio.aspx?id=1"}
        detail = (
            '<span>Código de anuncio: 1</span><a href="/default.aspx">Inicio</a>'
            '<div class="adjunto"><div class="adjunto-titulo">Bases</div>'
            '<a class="adjunto-descargar" href="documento.aspx?id=22&amp;modo=guardar">Descargar</a></div>'
        )
        parsed = enrich_notice(record, detail)
        self.assertEqual(parsed["codigo_anuncio"], "1")
        self.assertEqual(parsed["adjuntos"], [{
            "titulo": "Bases",
            "url": "https://villalgordodeljucar.sedipualba.es/tablondeanuncios/documento.aspx?id=22&modo=guardar",
        }])

    def test_legacy_official_announcement_list_keeps_every_document(self):
        page = ('<main><a href="http://villalgordodeljucar.es/wp-content/uploads/a.pdf">Aviso A</a>'
                '<a href="https://villalgordodeljucar.es/wp-content/uploads/b.pdf">Aviso B</a></main>')
        rows = parse_municipal_site(page, MUNICIPAL_ANNOUNCEMENTS, "anuncios")
        self.assertEqual([row["titulo"] for row in rows], ["Aviso A", "Aviso B"])
        self.assertTrue(all(row["url"].startswith("https://") for row in rows))

    @patch("municipio.adapters.villalgordo_del_jucar.requests.Session", FakeSession)
    @patch("municipio.adapters.villalgordo_del_jucar.time.sleep", lambda _delay: None)
    def test_reader_visits_every_exposed_archive_page_and_deduplicates(self):
        with unittest.mock.patch("municipio.adapters.villalgordo_del_jucar.Path.mkdir"):
            with unittest.mock.patch("municipio.adapters.villalgordo_del_jucar.Path.write_text"):
                result = VillalgordoDelJucarAdapter(
                    config={"evidence_dir": "/tmp/villalgordo-test-evidence"}
                ).read_anuncios(BOARD)
        self.assertEqual({row["documento_id"] for row in result.anuncios if row.get("documento_id")}, {"10", "11", "12"})
        self.assertEqual(len(result.anuncios), 4)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
