import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.granen import GranenAyuntamientoAdapter, parse_listing


def listing(title, notice_id, *, pages=1, selected=0):
    options = "".join(
        f'<option value="{i}"{" selected=\"selected\"" if i == selected else ""}>Página {i + 1} de {pages}</option>'
        for i in range(pages)
    )
    row = "" if title is None else (
        '<tbody><tr><td><a href="anuncio.aspx?id=' + str(notice_id) + '">Abrir</a></td>'
        '<td>10/02/2026 - 20/02/2026</td><td>' + title + '</td></tr></tbody>'
    )
    return '<table class="tabla"><thead><tr><th>Fecha</th><th>Anuncio</th></tr></thead>' + row + '</table>' + (
        f'<select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">{options}</select>' if pages > 1 else ''
    )


def detail(notice_id, title):
    return (
        '<div id="contenido"><div class="fechas-exposicion">Expuesto actualmente desde el día 10/02/2026</div>'
        f'<h2>{title}</h2><p>Código de anuncio: {notice_id}</p>'
        '<div class="adjunto"><span>Convocatoria</span><a href="documento.aspx?id=7&amp;modo=guardar">Descargar</a></div>'
        '</div>'
    )


class FakeResponse:
    def __init__(self, text):
        self.text = text
        self.url = "https://granen.sedipualba.es/tablondeanuncios/"

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self):
        self.posted = False

    def get(self, url, **kwargs):
        if "anuncio.aspx?id=11" in url:
            return FakeResponse(detail("11", "Convocatoria de empleo público"))
        if "anuncio.aspx?id=12" in url:
            return FakeResponse(detail("12", "Aprobación de planeamiento"))
        if "pub=false" in url:
            return FakeResponse(listing("Convocatoria de empleo público", 11, pages=2))
        return FakeResponse(listing(None, None))

    def post(self, url, data, **kwargs):
        self.posted = True
        return FakeResponse(listing("Aprobación de planeamiento", 12, pages=2, selected=1))


class GranenAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        rows, _, _ = parse_listing(listing("Convocatoria de empleo público", 11), "https://granen.sedipualba.es/tablondeanuncios/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-02-10")
        self.assertEqual(rows[0]["fecha_fin"], "2026-02-20")

    def test_archive_pagination_and_union(self):
        adapter = GranenAyuntamientoAdapter("granen", {})
        with tempfile.TemporaryDirectory() as temp_dir:
            adapter.evidence_dir = Path(temp_dir)
            with patch("municipio.adapters.granen.requests.Session", return_value=FakeSession()):
                result = adapter.read_anuncios("https://granen.sedipualba.es/tablondeanuncios/")
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)  # one archive-page postback
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Convocatoria de empleo público", "Aprobación de planeamiento"})
        employment = next(row for row in result.anuncios if "empleo" in row["titulo"].lower())
        self.assertEqual(employment["fuente"], "sedipualba")
        self.assertTrue(employment["adjuntos"])


if __name__ == "__main__":
    unittest.main()
