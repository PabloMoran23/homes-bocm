# Aínsa-Sobrarbe: fuentes y captura municipal

## Tablón oficial

- Tablón electrónico oficial Gestiona: <https://ainsa-sobrarbe.sedelectronica.es/board/>.
- Sede electrónica y acceso municipal: <https://ainsa-sobrarbe.sedelectronica.es/info.0>.
- Página de tablón de la web municipal: <https://www.xn--ansa-sobrarbe-wib.es/tabl%C3%B3n-de-anuncios>. En la consulta indica que no hay registros en “Actualidad” y enlaza a la sede electrónica; no se observa un segundo listado de avisos.
- Perfil del contratante enlazado desde la web municipal: <https://contrataciondelestado.es/>. Es un servicio de contratación separado y no se incorpora al tablón municipal.
- Transparencia está alojada en la sede electrónica, pero no se identificó un tablero oficial de avisos distinto del `/board/`.

La sede es Gestiona (`*.sedelectronica.es`); el manifest activa `anuncios.enabled` y fija la URL oficial, por lo que se usa el lector común. Se conserva cada categoría y procedimiento originales. No se aplican filtros de materias o fechas. El tablón público observado no ofrece un enlace o selector de archivo histórico: la cobertura verificable es el listado actualmente expuesto.

## Captura de verificación

Ejecución de `municipio.anuncios_runner.update` el 2026-12-06, con `manifest._output_dir` apuntando a `evidence/`:

- Estado: `ok`; 10 avisos, 1 clic AJAX, `truncated=false`, `complete=true`.
- Páginas: listado inicial más una continuación AJAX de Gestiona; sin páginas fallidas ni límite alcanzado.
- Fechas de publicación expresas: 2026-02-03 a 2026-12-03. No se añadieron fechas de fin no expuestas.
- Los 10 registros incluyen expediente y descripción. El tablón proporciona categoría y procedimiento: 6 categorías de origen y 6 procedimientos distintos. También expone título y URL de previsualización documental.
- Categorías observadas: Ordenanzas y reglamentos (4), Anuncios (2), Urbanismo (1), Bandos (1), Presupuesto (1), Empleo Público (1).
- Procedimientos observados: Aprobación o Modificación de Ordenanza Fiscal Reguladora (4), Procedimiento Genérico (2), Licencias de Actividad (1), Elecciones (1), Elaboración y Aprobación del Presupuesto (1), Planificación y Ordenación de Personal (1).
- Evidencia conservada: `evidence/ainsa-sobrarbe-board-source.html`, `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

La página municipal de tablón y la sede son enlaces oficiales públicos; el listado que entrega avisos es el de la sede. No se verificó un archivo histórico público, por lo que `complete` expresa que el listado expuesto se recorrió, no que se haya recuperado histórico cerrado.

## Planeamiento, licencias y otras fuentes

No se verificó un feed municipal fiable y estructurado de planeamiento ni un registro público exhaustivo de licencias concedidas. La web municipal y la sede ofrecen páginas/documentos institucionales puntuales, pero no un inventario que se pueda capturar con cobertura definida. Por ello `proyectos.enabled` y `licencias.enabled` están desactivados. El BOP de Huesca y la Plataforma de Contratación del Sector Público pueden contener publicaciones municipales, pero no se añaden: el boletín provincial general y el servicio de contratación separado quedan fuera del alcance del tablón, y no se identificó un archivo de ediciones dedicado exclusivamente a Aínsa-Sobrarbe.

La agenda no se captura (`schedule.enabled: false`). No se infieren fechas, geometrías ni coordenadas.
