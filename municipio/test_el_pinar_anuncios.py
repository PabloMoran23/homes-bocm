from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.el_pinar import ElPinarAyuntamientoAdapter
from municipio.adapters.el_pinar_anuncios import parse_archive_page
from municipio.adapters.registry import load_portal_adapter
from municipio.gestiona_board import BoardResult
from municipio.manifest import load_manifest


def archive_page(doc_id: str, title: str, day: str, next_page: bool = False) -> str:
    pager = (
        '''<a href="javascript:__doPostBack('ctl00$ctl00$MainContentPlaceHolder$PageContentPlaceHolder$edictosListView$dataPager$ctl02$ctl00','')">siguiente</a>'''
        if next_page else ""
    )
    return f'''<html><form id="aspnetForm"><input type="hidden" name="__VIEWSTATE" value="v">
      <input id="ctl00_ctl00_MainContentPlaceHolder_SideBarContentPlaceHolder_historicoCheckBox"
       name="history" type="checkbox" value="on"></form>
      <div class="panel"><a id="ctl00_ctl00_MainContentPlaceHolder_PageContentPlaceHolder_edictosListView_ctrl0_descripcionLinkButton"
       href='javascript:WebForm_DoPostBackWithOptions(new WebForm_PostBackOptions("event", "", false, "", "/publico/edictos/{doc_id}", false, true))'>Anuncio: ({day}) {title}</a>
       <span id="x_fecPublicacionLabel">15/07/2021</span><a title="Filtrar por entidad">AYUNTAMIENTO DE EL PINAR DEL HIERRO</a>
       <p class="margin-clear">{title}</p><strong>Número de expediente:</strong> EXP-{doc_id}</div>{pager}</html>'''


class FakeResponse:
    def __init__(self, text: str):
        self.text = text

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self, pages: list[str]):
        self.pages = pages
        self.posts: list[dict[str, str]] = []
        self.headers = {}

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return None

    def get(self, url: str, timeout: int):
        self.get_url = url
        if url.endswith("/ordenanzas"):
            return FakeResponse('<html>No existe ninguna publicación que cumpla con los datos del filtro</html>')
        return FakeResponse('<form id="aspnetForm"><input id="x_historicoCheckBox" name="history" type="checkbox" value="on"></form>')

    def post(self, url: str, data: dict[str, str], timeout: int):
        self.posts.append(data)
        return FakeResponse(self.pages[min(len(self.posts) - 1, len(self.pages) - 1)])


class ElPinarAdapterTests(unittest.TestCase):
    def test_archive_parses_non_urbanism_notice_and_date(self):
        page = archive_page("2021000072", "APROBACION DE LA RELACION DE PUESTOS DE TRABAJO RPT", "20210715")
        rows, next_target = parse_archive_page(page)
        self.assertIsNone(next_target)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "APROBACION DE LA RELACION DE PUESTOS DE TRABAJO RPT")
        self.assertEqual(rows[0]["fecha_publicacion"], "2021-07-15")
        self.assertIn("/publico/edictos/2021000072", rows[0]["url"])

    def test_read_anuncios_follows_archive_pagination_and_unions_current_board(self):
        page_one = archive_page("2021000072", "RPT", "20210715", next_page=True)
        page_two = archive_page("2021000071", "PLAN DE MOVILIDAD", "20210714")
        adapter = load_portal_adapter(load_manifest("el-pinar"))
        self.assertIsInstance(adapter, ElPinarAyuntamientoAdapter)
        session = FakeSession([page_one, page_two])
        board = BoardResult(
            board_url="https://elpinardeelhierro.sedelectronica.es/board/",
            anuncios=[{"id": "gestiona-current", "titulo": "Edicto actual"}],
            clicks=2,
            truncated=False,
        )
        with patch("municipio.adapters.el_pinar_anuncios.read_board", return_value=board) as read, patch(
            "municipio.adapters.el_pinar_anuncios.requests.Session", return_value=session
        ):
            result = adapter.read_anuncios(board.board_url)
        read.assert_called_once_with(board.board_url, delay_s=0.35, insecure_ssl=False)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(len(session.posts), 2)  # enable history, then next page
        self.assertEqual(session.posts[0]["history"], "on")
        self.assertEqual(
            session.posts[1]["__EVENTTARGET"],
            "ctl00$ctl00$MainContentPlaceHolder$PageContentPlaceHolder$edictosListView$dataPager$ctl02$ctl00",
        )


if __name__ == "__main__":
    unittest.main()
