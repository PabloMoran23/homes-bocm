# Puente Viesgo: fuentes y captura

## Tablón municipal

- Fuente oficial consultada: [Tablón de anuncios de la sede electrónica](https://puenteviesgo.sedelectronica.es/board/).
- La sede identifica el proveedor como esPublico Gestiona; se configura el lector compartido con `anuncios.enabled: true` y esa URL oficial. La sede también enlaza el tablón desde [su página de inicio](https://puenteviesgo.sedelectronica.es/info.0).
- No se encontró un archivo histórico separado ni un espejo municipal dedicado. El tablón consultado expone los anuncios vigentes y el lector Gestiona recorre el listado «Mostrar más» cuando está presente. En la lectura verificada el tablón devolvió cuatro avisos y no ofreció paginación adicional (`clicks: 0`).
- El [Boletín Oficial de Cantabria](https://boc.cantabria.es/) es un boletín general, no un tablón municipal dedicado ni un archivo de ediciones exclusivo de Puente Viesgo; por eso no se ingiere como fuente separada. Algunas entradas del tablón enlazan anuncios publicados en el BOC y quedan incluidas por el propio tablón. El [perfil de contratante](https://contrataciondelestado.es/wps/portal/plataforma) es un servicio de contratación general, no una réplica del tablón municipal.

## Captura real

Ejecución local de `municipio.anuncios_runner.update` el **2026-12-06** con `manifest._output_dir` dirigido a `evidence/`:

- Resultado: `status: ok`, 4 avisos, 0 clics de paginación, `truncated: false`, `complete: true`.
- Salidas: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Los cuatro registros quedan con `clase: pendiente` para clasificación posterior.
- Los anuncios conservan ID Gestiona estable, URL absoluta de vista previa, título, UUID de documento, expediente, descripción, fecha de publicación documentada, categoría y procedimiento originales. No se asignan fechas de fin cuando el tablón no las da.
- Datos observados en la lectura:

| Fecha de publicación | Título | Expediente | Categoría | Procedimiento |
| --- | --- | --- | --- | --- |
| 2026-12-03 | Anuncio BOC 3-12-2026 información pública aprobación definitiva modificación reglamento ayudas al Estudio | 558/2026 | Ordenanzas y reglamentos | Disposiciones Normativas |
| 2026-11-16 | Anuncio JUNTA VECINAL DE AÉS BOC 16-11-2026 aprobación definitiva Presupuesto 2026 | 43/2026 | Presupuesto | Acceso a la Información Pública |
| 2026-11-03 | Bando Convocatoria Ayudas al Estudio 2026, con modelo solicitud y resolución | 647/2026 | Ayudas y Subvenciones | Procedimiento Genérico |
| 2026-08-03 | Bando aprobación convocatoria ayudas natalidad 2026, Resolución con bases y modelo solicitud | 455/2026 | Ayudas y Subvenciones | Concesión de Subvenciones |

- La vista previa oficial de cada documento ofrece «Descargar una copia»; la captura compartida conserva la URL de vista previa como enlace documental, pero no copia los PDF ni sus enlaces temporales de descarga.
- Cobertura: lectura completa del listado público actual en el momento de la captura. No se afirma cobertura de anuncios retirados que no figuren en un archivo accesible; no se localizó un archivo público independiente.

## Planeamiento, licencias y calendario

- La web municipal ofrece una página informativa del [PGOU](https://puenteviesgo.es/Servicios_PGOU.html), que enlaza el [documento aprobado/publicado en 2012](https://puenteviesgo.es/DOCUMENTACION/PGOU_BocCantabria_2012-10911.pdf) y un visor externo (`http://pgou.puenteviesgo.es/`). Es documentación estática del instrumento vigente, no un inventario fiable de actuaciones urbanísticas activas o actualizaciones de expedientes. Por ello `proyectos.enabled: false`; los avisos urbanísticos nuevos que se publiquen en el tablón sí se capturan allí.
- No se encontró un registro público y fiable de licencias concedidas (`licencias.enabled: false`). No se encontró un calendario oficial de ejecución de proyectos (`schedule.enabled: false`).
- La captura de anuncios es independiente de estas fuentes de urbanismo y no reemplaza el documento del PGOU.

## Validación

- `python -m unittest municipio.test_puente_viesgo`: 2 tests, OK.
- Los tests cubren un anuncio de ayudas (no urbanismo), conservación de categoría/procedimiento/fechas y paginación con deduplicación entre páginas.
