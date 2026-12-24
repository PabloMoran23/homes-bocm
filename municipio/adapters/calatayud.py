"""Named instruments discovered from Calatayud's municipal urbanismo inventory."""
import hashlib
import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


class CalatayudAyuntamientoAdapter(AyuntamientoAdapter):
    SOURCE = "https://www.calatayud.es/urbanismo"
    WAIT_PAGE = re.compile(br"One moment,\s*please", re.I)
    WAIT_SECONDS = 6
    WAIT_ATTEMPTS = 4

    @classmethod
    def is_wait_page(cls, content: bytes | str) -> bool:
        raw = content.encode("utf-8", "replace") if isinstance(content, str) else (content or b"")
        return bool(cls.WAIT_PAGE.search(raw))

    @classmethod
    def fetch(cls, url, getter=None, sleeper=time.sleep):
        def _get(target):
            response = requests.get(
                target,
                timeout=25,
                headers={"User-Agent": "poc-bocm-calatayud/1.0"},
            )
            response.raise_for_status()
            return response.content

        getter = getter or _get
        last = b""
        for attempt in range(cls.WAIT_ATTEMPTS):
            last = getter(url)
            if not cls.is_wait_page(last):
                return last
            if attempt + 1 < cls.WAIT_ATTEMPTS:
                sleeper(cls.WAIT_SECONDS)
        raise ValueError("Municipal wait page")

    @classmethod
    def discover(cls, html):
        urls = []
        for a in BeautifulSoup(html, "html.parser").select("a[href]"):
            title = a.get_text(" ", strip=True).lstrip("- ")
            url = urljoin(cls.SOURCE, a["href"])
            if re.match(r"^(?:plan general|plan especial|anteproyecto urbanizaci[oó]n)", title, re.I) and url.startswith(cls.SOURCE + "/"):
                if url not in urls:
                    urls.append(url)
        if not urls or len(urls) > 30:
            raise ValueError("Missing or oversized instrument inventory")
        return urls

    @staticmethod
    def parse_detail(html, url):
        soup = BeautifulSoup(html, "html.parser")
        h = soup.select_one("h1.titulo")
        if not h:
            raise ValueError("Missing instrument heading")
        title = h.get_text(" ", strip=True)
        docs = {}
        if not re.match(r"^(?:plan general|plan especial|anteproyecto urbanizaci[oó]n)", title, re.I):
            raise ValueError("Unexpected instrument page")
        for a in soup.select("a[href]"):
            link = urljoin(url, a["href"])
            p = urlparse(link)
            if p.hostname != "www.calatayud.es" or not p.path.startswith("/admin/resources/planos/"):
                continue
            if not re.search(r"\.(?:pdf|zip|jpg|jpeg|png)$", p.path, re.I):
                continue
            label = a.get_text(" ", strip=True)
            if link not in docs or label.lower() != "archivos adjuntos":
                docs[link] = {"titulo": label, "url": link}
        if not docs:
            raise ValueError("Instrument has no actual document inventory")
        return {
            "id": "calatayud-proy-" + hashlib.sha256(url.encode()).hexdigest()[:14],
            "municipio": "Calatayud",
            "titulo": title,
            "tipo": "urbanizacion" if title.lower().startswith("anteproyecto") else "planeamiento_urbanistico",
            "fecha": None,
            "url": url,
            "source": "ayuntamiento",
            "origen": "instrumento_planeamiento_documentado",
            "documentos": list(docs.values()),
        }

    @staticmethod
    def _write(path, rows):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(path.suffix + ".tmp")
        temp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        temp.replace(path)
        return {"rows": len(rows), "status": "ok"}

    def backfill_proyectos(self, out_jsonl):
        rows = []
        for url in self.discover(self.fetch(self.SOURCE)):
            time.sleep(0.35)
            rows.append(self.parse_detail(self.fetch(url), url))
        return self._write(out_jsonl, rows)

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl):
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)
