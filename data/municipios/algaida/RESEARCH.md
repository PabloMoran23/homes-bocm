# Algaida: investigación de fuentes oficiales

## Tablón municipal

- Fuente de captura: [Tauler d'anuncis de la Seu Electrònica d'Algaida](https://ajalgaida.sedelectronica.es/board/), plataforma Gestiona de esPublico. La [web oficial del Ayuntamiento](https://ajalgaida.net/ca/urbanisme-i-habitatge) enlaza la sede `ajalgaida.sedelectronica.es`; las páginas municipales y documentos publicados también identifican esta sede.
- El tablón público muestra las exposiciones vigentes y el botón «Mostrar més» de Gestiona. No aplica filtros de texto, materia, categoría ni fecha. No encontré una opción de archivo público de exposiciones caducadas en el tablón.
- Captura en vivo de `anuncios_runner.update`: 7 de diciembre de 2026 UTC. Se visitó la página inicial y una respuesta Wicket de «Mostrar més» (2 respuestas guardadas); el lector devolvió 17 anuncios y `truncated=false` (`clicks=1`, `complete=true`). Evidencia HTML y listado capturado: `evidence/board-page-01.html`, `evidence/board-page-02.html`, `evidence/board-evidence.json`, `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- Los 17 avisos tienen título, URL pública de vista previa, UUID de documento, expediente, categoría original, procedimiento original, descripción y fecha de publicación documentada. Las fechas ISO van de `2024-05-21` a `2026-12-04`. Ninguno muestra fecha de fin en la fila del tablón. Categorías originales: Ocupació pública (6), Anuncis (6), Ajudes i Subvencions (3), Edictes (1) y Urbanisme (1). Se conservaron todos como `pendiente` para clasificación posterior.
- El sitio municipal aún conserva un enlace antiguo a `https://www.seu-e.net/algaida/`, que responde 404. La ruta antigua de edictos del sitio municipal tampoco está disponible. No son fuentes actuales adicionales: la sede activa enlazada por el Ayuntamiento es el tablón Gestiona indicado arriba. No localicé un archivo público histórico accesible; la cobertura está completa para el listado que el tablón expone en esta captura, no para anuncios retirados que el sitio ya no ofrece.
- El perfil de contratante de la sede (`https://ajalgaida.sedelectronica.es/contractor-profile-list`) es un servicio separado de contratación, no un listado del tablón. El BOIB es un boletín general de ámbito balear, no un espejo municipal dedicado. No se incluyen esas fuentes externas como avisos del tablón.

## Planeamiento municipal

- Índice municipal de urbanismo: [URBANISME](https://ajalgaida.net/ca/arxius-i-documents/urbanisme), con apartados de instrumentos en vigor y en trámite.
- El [documento de Normes Subsidiàries](https://ajalgaida.net/ca/normes-subsidiaries-del-municipi-dalgaida) enlaza el PDF oficial `NNSS publicacio_10setembre05_vigent.pdf`.
- La página del [Catàleg de Patrimoni del Municipi d’Algaida](https://ajalgaida.net/ca/cataleg-de-patrimoni-del-municipi-dalgaida-aprovacio-provisional) declara aprobación provisional y expone memoria, normas y planos como cuatro adjuntos PDF. Es un instrumento municipal en trámite.
- La captura separada de proyectos en `evidence/proyectos.jsonl` contiene estos dos registros, sin fechas ni geometría inventadas. Se guardaron las páginas consultadas en `evidence/planning-vigent.html` y `evidence/planning-tramit.html`. El índice del Ayuntamiento también enlaza un «Arxiu d'Urbanisme» del Consell de Mallorca, pero el enlace histórico al listado devolvió 404 y no ofreció una fuente adicional verificable.
- Por tanto, `proyectos.enabled=true` se basa en los documentos municipales oficiales de planeamiento; la cobertura no pretende inventariar todas las licencias u obras individuales. No se verificó un registro público fiable de licencias concedidas (`licencias.enabled=false`).

## Configuración y límites

- `portal.adapter` apunta a `municipio.adapters.algaida:AlgaidaAyuntamientoAdapter`; la captura de anuncios usa el lector compartido Gestiona y la URL oficial fijada en `anuncios.board_url`.
- Código INE `07004`, provincia `Illes Balears`, comunidad autónoma `illes-balears`. `schedule.enabled=false` y `geocode.jitter_missing=false`.
- La fuente primaria del tablón respondió correctamente y el recorrido llegó al final anunciado por Gestiona; no hay una brecha de páginas en la captura. El límite es la ausencia de archivo histórico público en el sitio, no una omisión por tema o antigüedad.
