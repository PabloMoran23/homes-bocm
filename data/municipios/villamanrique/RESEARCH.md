# Villamanrique: investigación de fuentes

## Tablón municipal

Captura pública realizada el **2026-12-06** mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. La sede Gestiona respondió correctamente desde [tablón de anuncios de Villamanrique](https://villamanrique.sedelectronica.es/board/).

- Página del tablón consultada: 1; anuncios devueltos: 2; clics de paginación: 0. La respuesta no ofreció control «Mostrar más» ni una página de archivo. El listado se capturó sin filtrar por materia.
- Se abrieron las dos páginas públicas de documento y se conservaron el HTML y los PDF expuestos en sus visores. No se encontraron otros adjuntos.
- Los dos registros permanecen con `clase: pendiente`; se conservan categoría, procedimiento, descripción, expediente y fecha del tablón.
- `anuncios_state.json` marca `complete: false` porque no se pudo consultar el eTablón municipal de la Diputación; la captura Gestiona sí entregó sus dos filas visibles.

| Título publicado | Publicación | Categoría | Procedimiento | Expediente |
| --- | --- | --- | --- | --- |
| ANUNCIO ADMINITOS Y EXCLUIDOS PROGRAMA APOYO ACTIVO AL EMPLEO | 2026-11-26 | Anuncios | Concesión de Subvenciones | 319/2026 |
| Listado candidatos a jurado | 2025-02-04 | Anuncios | Administración Electrónica | 132/2025 |

La sede municipal oficial es [villamanrique.sedelectronica.es](https://villamanrique.sedelectronica.es/info.0). La web municipal enlaza a esa sede en [villamanrique.net](https://www.villamanrique.net/). La sede de la Diputación presenta una [página dedicada a Villamanrique](https://sedescr.dipucr.es/villamanrique/) cuyo enlace «TABLÓN DE EDICTOS» lleva al [eTablón municipal de la Diputación](https://etablon.dipucr.es:4443/eTablon/tablon.jsf?entidad=065). Esa URL respondió HTTP 200, pero devolvió una página de error de JSF: `Cant instantiate class: es.dipucr.tablon.view.beans.BeanEntidad`. No se pudo leer ni confirmar que estuviera vacía. La alternativa municipal Gestiona sí entregó anuncios; por ello se conserva esa captura y `truncated: true` señala el espejo oficial fallido.

No se localizó un archivo público separado del tablón Gestiona. El [BOP general de Ciudad Real](https://bop.dipucr.es/) y el perfil de contratante son enlaces útiles para búsquedas externas, pero no son tablones municipales ni archivos dedicados y quedan fuera de esta captura.

## Planeamiento

La página oficial regional de [Instrumentos de Planeamiento Municipal](https://urbanismo.castillalamancha.es/planeamiento/planeamiento-municipal/instrumento-planeamiento-municipal) explica que conserva depósitos documentales informativos y advierte que pueden faltar modificaciones aprobadas por los ayuntamientos. El inventario oficial del [Ministerio de Vivienda y Agenda Urbana para Castilla-La Mancha](https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/2024_06_27_Castilla-La-Mancha.pdf) identifica Villamanrique (INE 13090) con **Plan General**, año **2019**. La noticia oficial regional sobre su aprobación por la Comisión Provincial está en [castillalamancha.es](https://www.castillalamancha.es/actualidad/notasdeprensa/la-comision-provincial-de-urbanismo-aprueba-el-plan-de-ordenacion-municipal-de-villamanrique-y-la).

Se conserva ese instrumento verificado como proyecto, sin atribuir fecha completa de aprobación, geometría ni estado actual de modificaciones. `publication_ready` queda en `false`. La documentación oficial consultada es un inventario general, no un feed de expedientes de planeamiento en curso.

## Evidencia local y límites

`evidence/anuncios.jsonl` y `evidence/anuncios_state.json` conservan la salida de la captura. También se guardaron las respuestas HTML del tablón municipal y del eTablón provincial, con sus metadatos HTTP, para documentar el resultado y el fallo reproducible. El tablón municipal expuso fecha de publicación, expediente, procedimiento, categoría, descripción y enlace de vista/PDF en los dos avisos. No expuso fecha final ni un archivo separado. La consulta del eTablón provincial falló y queda como la única carencia de cobertura conocida.

Licencias y calendario de sesiones permanecen desactivados; no se verificó un registro público de licencias concedidas ni un calendario municipal fiable.
