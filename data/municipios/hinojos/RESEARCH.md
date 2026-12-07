# Hinojos: fuentes y captura

## Tablón oficial

- Fuente principal: [Tablón de anuncios de la sede electrónica de Hinojos](https://hinojos.sedelectronica.es/board/), plataforma Gestiona. Se configura `anuncios.enabled: true` y se usa el lector compartido `municipio.gestiona_board`; el adapter se registra como `municipio.adapters.hinojos:HinojosAyuntamientoAdapter`.
- El tablón carga 10 avisos inicialmente y el botón «Mostrar más» recupera los siguientes mediante cuatro peticiones AJAX con sesión. La lectura verificada visitó el tablón inicial y realizó cuatro páginas/cargas sucesivas: 5 respuestas en total. Gestiona reutiliza el mismo endpoint AJAX con un token Wicket de sesión.
- No se encontró una página de archivo separada: el propio listado paginado muestra avisos de distintas antigüedades, incluidos registros con fecha de publicación 2015-11-24. No se halló en la sede una fuente municipal adicional de boletines o tablones. La página municipal que ofrece información general y noticias es [hinojos.es](https://www.hinojos.es/es/); no se identificó allí un tablón oficial de edictos independiente. Se consultó también el [portal municipal de ordenanzas](https://www.hinojos.es/es/ayuntamiento/ordenanzas/), pero es información normativa y no un tablón de anuncios.
- Cobertura de límites: no se aplicó filtro de asunto, categoría o fecha. Lectura completa, sin tope alcanzado, errores ni páginas repetidas sin avance (`truncated: false`). No se incorpora el BOP de Huelva general ni la contratación provincial independiente; son fuentes provinciales separadas, no un espejo municipal dedicado.

## Captura real

Ejecución el 2026-12-07 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`:

- Resultado: `status=ok`, 46 anuncios, 4 cargas AJAX, `complete=true`, 46 IDs únicos y estables generados por Gestiona a partir de sede y UUID de documento.
- Fechas de publicación proporcionadas: 2015-11-24 a 2026-12-04. Los 46 registros tienen fecha de publicación, expediente, procedimiento, categoría, descripción y URL absoluta a su documento/preview. La fuente no proporcionó fecha de fin en ninguno. No se derivaron fechas de los títulos.
- Categorías originales: Anuncios (28), Ordenanzas y reglamentos (13), Urbanismo (1), Empleo Público (4).
- Procedimientos originales: Procedimiento Genérico (20), ORDENANZAS (10), Selecciones de Personal y Provisiones de Puestos (5), Modificaciones Presupuestarias (3), Aprobación o Modificación de Ordenanza Fiscal Reguladora (2), Actuaciones Urbanísticas (1), Contrataciones Patrimoniales (1), Datos de la Vía Pública (1), Planificación y Ordenación de Personal (1), Concesión de Subvenciones (1), Disposiciones Normativas (1).
- La captura incluye materias no urbanísticas: empleo, modificaciones presupuestarias, ordenanzas, subvenciones y cesiones patrimoniales, entre otras. Todos se dejan como `pendiente` para clasificación posterior.
- Evidencia local reproducible de esta lectura: [anuncios.jsonl](../../../evidence/anuncios.jsonl) y [anuncios_state.json](../../../evidence/anuncios_state.json).

## Planeamiento, licencias y otras fuentes

- El portal de transparencia municipal tiene el indicador [«Se publican (y se mantienen publicados) las modificaciones aprobadas del PGOU y los Planes parciales aprobados»](https://www.hinojos.es/es/gobierno-abierto/portal-transparencia/resultados-de-transparencia/Se-publican-y-se-mantienen-publicados-las-modificaciones-aprobadas-del-PGOU-y-los-Planes-parciales-aprobados.-00023/). La página accesible no expone documentos, registros de expedientes ni enlaces de descarga. Por ello no constituye un feed de planeamiento verificable para generar proyectos; `proyectos.enabled: false` y el adapter escribe un inventario vacío con el motivo documentado.
- Como antecedente oficial, la Junta publicó la resolución de cumplimiento del PGOU en el [BOJA de 25-05-2015](https://www.juntadeandalucia.es/boja/2015/98/11) y una resolución de aprobación en el [BOJA de 24-06-2014](https://www.juntadeandalucia.es/boja/2014/119/17). Son publicaciones concretas, no un feed municipal actual de instrumentos/proyectos ni una lista de anuncios municipales para añadir a la captura.
- No se verificó un registro público fiable de licencias concedidas: `licencias.enabled: false`. No se verificó agenda o calendario municipal de ejecución: `schedule.enabled: false`. No se añaden coordenadas y `geocode.jitter_missing: false`.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_hinojos` ejecutó 1 prueba correctamente. La prueba reproduce dos páginas con respuesta Wicket y verifica que se conserva un aviso de empleo (no urbanismo), que la paginación termina completa y que la fecha queda en ISO.
