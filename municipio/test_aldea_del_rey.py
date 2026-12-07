import unittest
from types import SimpleNamespace

from municipio.adapters.aldea_del_rey import (
    AldeaDelReyAyuntamientoAdapter,
    parse_dipu_mirror,
    parse_etablon_page,
    parse_municipal_archive,
)


def _row(title, filename, description, origin, category, validity="01 Dec 2026 → 25 Dec 2026"):
    return f'''<tr class="rich-table-row"><td><a class="publicacion" onclick="jsfcljs(document.getElementById('j_id20'),{{'doc':'doc','nombreArchivo':'{filename}'}});return false">{title}</a></td><td>{description}</td><td>{origin}</td><td>{category}</td><td>{validity}</td></tr>'''


def _etablon_page(rows, page=1, total_pages=1):
    pager = '<table id="j_id20:scroll_table">'
    for number in range(2, total_pages + 1):
        pager += f'''<td onclick="Event.fire(this, 'rich:datascroller:onscroll', {{'page': '{number}'}});">{number}</td>'''
    pager += '</table>'
    return f'''<html><form id="j_id20" action="/eTablon/tablon.jsf"><input name="j_id20" value="j_id20"><input name="javax.faces.ViewState" value="view-{page}"></form><table id="j_id20:tabla_publicaciones">{rows}</table>{pager}</html>'''


class _FakeSession:
    def __init__(self, pages):
        self.pages = iter(pages)
        self.headers = {}
        self.posts = []

    def get(self, url, timeout):
        return next(self.pages)

    def post(self, url, data, timeout, headers):
        self.posts.append((url, dict(data), dict(headers)))
        return next(self.pages)


def _response(html):
    return SimpleNamespace(
        text=html,
        url="https://etablon.dipucr.es:4443/eTablon/tablon.jsf?entidad=055",
        raise_for_status=lambda: None,
    )


class AldeaDelReyParserTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = _etablon_page(_row(
            "Acta 1-2026 Comité antifraude", "37381.pdf",
            "Sesión del Comité antifraude conforme al Plan Antifraude del Ayuntamiento.",
            "Administración Local", "Otros/Varios: Acta", "02 Sep 2026 → 31 Dec 2026",
        ))
        (notice,) = parse_etablon_page(page)
        self.assertEqual(notice["titulo"], "Acta 1-2026 Comité antifraude")
        self.assertEqual(notice["categoria"], "Otros/Varios: Acta")
        self.assertEqual(notice["fecha_publicacion"], "2026-09-02")
        self.assertEqual(notice["fecha_fin"], "2026-12-31")
        self.assertEqual(notice["url"], "https://sedescr.dipucr.es/contenido/general/etablon/repositorio/055/37381.pdf")

    def test_archive_pages_are_followed_and_union_with_current_list(self):
        latest = _etablon_page(_row("Aviso actual", "latest.pdf", "Descripción", "Ayuntamiento", "Otros/Varios"))
        # Presence of the official history control is required for archive traversal.
        latest = latest.replace("</form>", "</form><a class='enlace_historico' onclick='historico()'>Ver Histórico</a>")
        archive_first = _etablon_page(_row("Aviso archivado 1", "old1.pdf", "Descripción 1", "Ayuntamiento", "Otros/Varios"), total_pages=2)
        archive_second = _etablon_page(_row("Aviso archivado 2", "old2.pdf", "Descripción 2", "Ayuntamiento", "Otros/Varios"), page=2)
        adapter = AldeaDelReyAyuntamientoAdapter("aldea-del-rey", {})
        adapter.session = _FakeSession([_response(latest), _response(archive_first), _response(archive_second)])
        rows, pages, truncated = adapter._etablon()
        self.assertEqual(pages, 3)
        self.assertFalse(truncated)
        self.assertEqual({row["titulo"] for row in rows}, {"Aviso actual", "Aviso archivado 1", "Aviso archivado 2"})
        self.assertEqual(adapter.session.posts[1][1]["j_id20:scroll"], "2")

    def test_municipal_archive_keeps_category_and_date(self):
        html = '''<article class="post post-4711 category-anuncios"><h2><a href="https://www.aldeadelrey.es/aviso/">Aviso de horario</a></h2><time datetime="2026-11-20T09:00:00+01:00">20 noviembre</time><div class="cat-links"><a>Anuncios</a></div><div class="entry-summary"><p>Horario especial.</p></div></article>'''
        (notice,) = parse_municipal_archive(html, "https://www.aldeadelrey.es/category/anuncios/")
        self.assertEqual(notice["id"], "aldea-del-rey-web-4711")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-20")
        self.assertIn("Anuncios", notice["categoria"])

    def test_diputacion_mirror_retains_documented_publication_date(self):
        html = '''<h3><a href="https://sedescr.dipucr.es/contenido/general/etablon/repositorio/055/12345.pdf">Aviso de servicio</a></h3><p>(publicado el 2026-12-01 06:59:59)</p><p>Descripción del aviso</p>'''
        (notice,) = parse_dipu_mirror(html)
        self.assertEqual(notice["fecha_publicacion"], "2026-12-01")
        self.assertEqual(notice["documento_id"], "12345")


if __name__ == "__main__":
    unittest.main()
