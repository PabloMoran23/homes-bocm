import unittest
from unittest.mock import patch

from municipio.adapters.bimenes import (
    ARCHIVE_URL,
    BOARD_URL,
    BimenesAyuntamientoAdapter,
    parse_planning_inventory,
)


def notice_row(notice_id, title, dates):
    return f'''<tr><td><a href="/tablondeanuncios/anuncio.aspx?id={notice_id}" title="Ver"></a></td>
    <td>{dates}</td><td>{title}</td></tr>'''


def listing(rows, pages=1, years=()):
    page_options = "".join(f'<option value="{idx}">Página {idx + 1} de {pages}</option>' for idx in range(pages))
    year_options = "".join(f'<option value="{year}">{year}</option>' for year in years)
    return f'''<html><form><input type="hidden" name="__VIEWSTATE" value="v">
    <select name="ctl00$ctl00$cphM$cph$ddlAño">{year_options}</select>
    <select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">{page_options}</select>
    <table>{rows}</table></form></html>'''


class FakeResponse:
    def __init__(self, url, text):
        self.url = url
        self.content = text.encode()
        self.text = text

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self):
        self.headers = {}

    def get(self, url, timeout=0):
        if url == BOARD_URL:
            return FakeResponse(url, listing(notice_row("100", "ANUNCIO DE EMPLEO", "02/12/2026 - 12/12/2026"), pages=2))
        if url == ARCHIVE_URL:
            return FakeResponse(url, listing("", years=(2026, 2025)))
        if "anuncio.aspx?id=" in url:
            notice_id = url.rsplit("=", 1)[1]
            return FakeResponse(url, f'<html><body>Código de anuncio: {notice_id} Documentos del anuncio</body></html>')
        if "documento.aspx" in url:
            return FakeResponse(url, "PDF")
        raise AssertionError(url)

    def post(self, url, data, timeout=0):
        target = data.get("__EVENTTARGET", "")
        if target.endswith("ddlPaginaAnuncios") and url == BOARD_URL:
            return FakeResponse(url, listing(notice_row("101", "BANDO DE TRÁFICO", "01/12/2026 - 03/12/2026"), pages=2))
        if url == ARCHIVE_URL and data.get("ctl00$ctl00$cphM$cph$ddlAño") == "2026":
            return FakeResponse(url, listing(notice_row("102", "Ordenanza de circulación", "30/11/2026 - 30/12/2026"), pages=2))
        if target.endswith("ddlPaginaAnuncios") and url == ARCHIVE_URL:
            return FakeResponse(url, listing(notice_row("103", "Subvenciones municipales", "29/11/2026 - 29/12/2026"), pages=2))
        if url == ARCHIVE_URL and data.get("ctl00$ctl00$cphM$cph$ddlAño") == "2025":
            return FakeResponse(url, '<html><body>No se han encontrado anuncios</body></html>')
        raise AssertionError((url, data))


class BimenesAdapterTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_paginates(self):
        with patch("municipio.adapters.bimenes.requests.Session", return_value=FakeSession()):
            result = BimenesAyuntamientoAdapter().read_anuncios(BOARD_URL)
        self.assertFalse(result.truncated)
        self.assertGreaterEqual(result.clicks, 4)
        ids = {row["id"] for row in result.anuncios}
        self.assertEqual(ids, {"bimenes-sedipualba-100", "bimenes-sedipualba-101", "bimenes-sedipualba-102", "bimenes-sedipualba-103"})
        employment = next(row for row in result.anuncios if row["documento_id"] == "100")
        self.assertEqual(employment["titulo"], "ANUNCIO DE EMPLEO")
        self.assertEqual(employment["fecha_publicacion"], "2026-12-02")

    def test_planning_inventory_keeps_official_documents(self):
        html = '<a href="/documents/1/plan.pdf">Normas urbanísticas</a>'
        rows = parse_planning_inventory(html)
        self.assertEqual(rows[0]["codigo_ine"], "33006")
        self.assertEqual(rows[0]["documentos"][0]["titulo"], "Normas urbanísticas")


if __name__ == "__main__":
    unittest.main()
