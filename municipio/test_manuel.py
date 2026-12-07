import unittest
from urllib.parse import parse_qs

from municipio.adapters.manuel import ARCHIVE, BOARD, HOST, RSS, _parse_rows, read_anuncios


def row(doc_id, title, dates):
    return (f'<tr class="clickable"><td><a href="https://{HOST}/tablondeanuncios/anuncio.aspx?id={doc_id}">ver</a></td>'
            f'<td>{dates}</td><td>{title}</td></tr>')


def page(rows, selected=0, total=1):
    options = ''.join(f'<option value="{i}"{" selected=\"selected\"" if i == selected else ""}>Página {i + 1} de {total}</option>' for i in range(total))
    return ('<html>Listado de anuncios publicados<form><input type="hidden" name="__VIEWSTATE" value="v">'
            '<input type="hidden" name="__EVENTVALIDATION" value="e">'
            + ''.join(rows) + '<select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">' + options + '</select></form></html>')


def detail(title, doc_id):
    return (f'<h2>{title}</h2><span id="ctl00_ctl00_cphM_cph_lblCodigo">Codi d\'anunci {doc_id}</span>'
            f'<div class="adjunto" data-clickable-url="https://{HOST}/documento.aspx?id=7&amp;modo=abrir">'
            f'<div class="adjunto-titulo">{title} PDF</div><a class="adjunto-descargar" href="/documento.aspx?id=7&amp;modo=guardar">PDF</a></div>')


class ManuelBoardTests(unittest.TestCase):
    def test_extracts_notice_and_dates(self):
        rows, _, _ = _parse_rows(page([row('1', 'Convocatòria de plenari', '4/5/2026 - 20/5/2026')]), BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['fecha_publicacion'], '2026-05-04')
        self.assertEqual(rows[0]['fecha_fin'], '2026-05-20')
        self.assertEqual(rows[0]['documento_id'], '1')

    def test_union_reads_non_urban_notice_and_all_archive_pages(self):
        requests = []

        def fake_fetch(request):
            url = request.full_url
            requests.append((url, request.data))
            if url == BOARD:
                return page([row('1', 'Convocatòria de plenari', '4/5/2026 - 20/5/2026')]).encode()
            if url == RSS:
                return (f'<rss><channel><item><title>Convocatòria de plenari</title>'
                        f'<link>https://{HOST}/tablondeanuncios/anuncio.aspx?id=1</link>'
                        f'<pubDate>Mon, 04 May 2026 00:00:00 GMT</pubDate></item></channel></rss>').encode()
            if url == ARCHIVE and request.data:
                page_index = int(parse_qs(request.data.decode()).get('ctl00$ctl00$cphM$cph$ddlPaginaAnuncios', ['0'])[0])
                return page([row('2', 'Edicte de bases d’ajuda cultural', '1/3/2026 - 10/3/2026')], page_index, 2).encode()
            if url == ARCHIVE:
                return page([row('1', 'Convocatòria de plenari', '4/5/2026 - 20/5/2026')], 0, 2).encode()
            if 'id=1' in url:
                return detail('Convocatòria de plenari', '1').encode()
            if 'id=2' in url:
                return detail('Edicte de bases d’ajuda cultural', '2').encode()
            raise AssertionError(url)

        result = read_anuncios(BOARD, fetch=fake_fetch, sleep=lambda _: None)
        self.assertFalse(result.truncated)
        self.assertEqual({r['documento_id'] for r in result.anuncios}, {'1', '2'})
        self.assertEqual(result.clicks, 6)
        notice = next(r for r in result.anuncios if r['documento_id'] == '1')
        self.assertIn('manuel-sedipualba-anuncio-', notice['id'])
        self.assertEqual(notice['fuente'], 'sedipualba')
        self.assertEqual(notice['fecha_publicacion'], '2026-05-04')
        self.assertEqual(notice['adjuntos'][0]['url'], f'https://{HOST}/documento.aspx?id=7&modo=guardar')
        self.assertTrue(any(url == ARCHIVE and data for url, data in requests))
        self.assertIn('Convocatòria de plenari', notice['titulo'])

    def test_nonofficial_board_rejected(self):
        with self.assertRaises(ValueError):
            read_anuncios('https://example.org/board', fetch=lambda _: b'')


if __name__ == '__main__':
    unittest.main()
