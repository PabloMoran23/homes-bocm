# Potes — fuentes de anuncios y cobertura

Captura en vivo realizada el 2026-12-06 con `municipio.anuncios_runner.update` y el manifest del municipio apuntando a `evidence/`. Resultado: 266 anuncios únicos, `complete: true`, `truncated: false`; todos quedan como `pendiente` para clasificación posterior. La evidencia de captura está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Fuentes oficiales consultadas

1. **Tablón municipal activo de la sede Gestiona:** [https://potes.sedelectronica.es/board/](https://potes.sedelectronica.es/board/). Se leyó con el lector compartido `municipio.gestiona_board.read_board`; el tablón mostró 8 anuncios y no expuso botón de más publicaciones ni archivo histórico. Los 8 registros tienen fecha de publicación explícita, expediente, título, procedimiento y categoría originales, descripción y enlace de vista del documento. Fechas: 2024-05-08 a 2026-12-02.
2. **Archivo específico del Ayuntamiento de Potes en el BOC:** [https://www.cantabria.es/web/boc/todos/-/categories/6802366](https://www.cantabria.es/web/boc/todos/-/categories/6802366). El propio sitio municipal enlaza a esta categoría como “Potes en el Boletín Oficial de Cantabria”. La categoría informaba 264 publicaciones en seis páginas: página inicial y páginas Liferay 2–6 (delta de 50; la última muestra 14). Se capturaron 258 identificadores BOC distintos; las filas repetidas del archivo se consolidan por identificador estable. Los 258 registros tienen título, fecha, código BOC, categoría, URL de origen y PDF adjunto; 257 muestran además el procedimiento/tipo original `ORD` o `EXTRACTO`. Fechas: 2018-03-05 a 2026-11-25. Categorías principales capturadas: Economía, Hacienda y Seguridad Social (118), Autoridades y Personal (49), Otros Anuncios (42), Disposiciones Generales (22), Contratación Administrativa (16), Subvenciones y Ayudas (11). Incluye asuntos de empleo, fiscalidad, contratación, subvenciones, normativa, urbanismo y otros; no se filtra por tema.

El total del JSONL es la unión de ambas fuentes con las categorías originales y los enlaces a documentos conservados. El BOC regional general no se consulta como fuente separada: únicamente se incluye la categoría oficial dedicada a Potes. El perfil de contratante de la sede es un servicio de contratación separado, fuera del tablón y de este alcance.

## Otras páginas verificadas y límites

- [Normativas municipales](https://www.potes.es/normativas/) publica el PGOU aprobado y una relación estática de modificaciones y normativa; no es un feed de expedientes/proyectos en curso. Los anuncios urbanísticos que sí se publican en el tablón o en el archivo BOC se capturan como anuncios.
- [Consulta Pública Previa](https://www.potes.es/ayuntamiento/consulta-publica-previa/) presenta un formulario de contacto, no un listado público de consultas o anuncios.
- La sede enlaza su perfil de contratante, pero es una plataforma de contratación separada; no se trata como un tablón municipal.
- No se encontró un archivo histórico propio para los anuncios retirados del tablón Gestiona. El archivo municipal dedicado del BOC sí se recorre completo. Por tanto, los anuncios históricos que nunca se publicaron en el BOC y ya no aparecen en el tablón activo no son recuperables desde las páginas públicas verificadas; no se observaron páginas fallidas ni límites de paginación durante esta captura.

No se verificó un feed fiable de proyectos urbanísticos municipales: la página de normativa documenta instrumentos aprobados, y los trámites ofrecen solicitudes, no un registro de proyectos. Por ello `proyectos.enabled: false`. `licencias.enabled` y `schedule.enabled` también quedan desactivados; no se infieren fechas ni coordenadas.
