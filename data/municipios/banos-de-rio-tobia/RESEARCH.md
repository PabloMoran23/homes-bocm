# Baños de Río Tobía: fuentes y captura

Verificación realizada el **2026-12-06** mediante lectura pública de la sede y ejecución local de `municipio.anuncios_runner.update`.

## Tablón municipal

- Fuente capturada: [Tablón de anuncios de la sede electrónica municipal](https://ayunbrt.sedelectronica.es/board/).
- Plataforma: Gestiona (`ayunbrt.sedelectronica.es`). Se configuró `anuncios.enabled: true` y la URL oficial en el manifest; el lector compartido `municipio.gestiona_board.read_board` recorrió el tablón sin filtros.
- Páginas: se visitó la página de listado; mostró cuatro avisos y no expuso botón «Mostrar más» ni control de página. El lector hizo 0 peticiones de paginación, obtuvo 4 filas y señaló captura completa (`truncated: false`). No se encontró una sección de archivo histórico en la página del tablón o en la navegación inspeccionada. La sede principal redirige repetidamente al acceso; el `/board/` directo sí es de lectura pública.
- Metadatos: los cuatro registros traen título, expediente, procedimiento, categoría `Anuncios`, descripción, fecha de publicación y enlace de vista previa del documento. No se mostró fecha de fin ni enlace de adjuntos separado. Todos permanecen `clase: pendiente` para clasificación posterior.

| Fecha publicada | Título | Procedimiento | Expediente | Fuente |
|---|---|---|---|---|
| 2026-11-30 | Anuncio de la convocatoria | Convocatoria de El Pleno | PLN/2026/14 | [Documento](https://ayunbrt.sedelectronica.es/preview-document/569aa124-e3b5-4ece-86e6-b69fa3112bb1) |
| 2026-11-26 | 261125.-Anuncio_cobranza_cuota_2026_Tramo_I_FIRMADO | Procedimiento Genérico | 454/2026 | [Documento](https://ayunbrt.sedelectronica.es/preview-document/29d7ce60-66b4-466f-9021-e960080ace19) |
| 2026-11-25 | BOR-Publicación lista Admitidos-Excluidos-Tribunal y Fecha celebración primer ejercicio | Selecciones de Personal y Provisiones de Puestos | 323/2026 | [Documento](https://ayunbrt.sedelectronica.es/preview-document/bc886e3c-62db-4b0b-991c-62b47672a15a) |
| 2026-10-06 | Publicación Bor , Anuncio Tasas 1 semestre 2026 | Padrón Fiscal | 366/2026 | [Documento](https://ayunbrt.sedelectronica.es/preview-document/392b5f1a-c6c9-45ba-b68f-220c13fb2c7e) |

La captura incluye asuntos no urbanísticos (cobranza y padrón fiscal) junto con convocatoria y selección de personal. No se aplicaron filtros por tema, categoría o fecha. La corrida quedó guardada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: estado `complete: true`, 4 avisos, 0 clics de paginación.

## Fuentes adicionales y límites

- La sede enlaza [Transparencia](https://ayunbrt.sedelectronica.es/transparency), que es un portal documental, no otro tablón o archivo de anuncios expuestos; no se encontró allí un listado municipal paralelo de anuncios.
- Se identificó el [Plan General Municipal, catálogo](https://www.ayunbrt.es/pgm/09_CATALOGO_1.pdf), publicación estática histórica. La web municipal `https://www.ayunbrt.es/` y la carpeta `/pgm/` devolvieron HTTP 403 en el acceso directo usado para revisar si hay un inventario actual de planeamiento. Sin un feed verificable de instrumentos o expedientes activos, `proyectos.enabled` queda en `false`; el PDF histórico no se presenta como inventario actual.
- El [Boletín Oficial de La Rioja](https://web.larioja.org/bor-portada/) es un boletín general, no un espejo dedicado al tablón municipal ni un archivo de ediciones emitidas por el Ayuntamiento; queda fuera del capture scope. Es útil para consultar publicaciones regladas, incluidas las urbanísticas, pero no se reporta como omisión del tablón. La [búsqueda de anuncios BOR](https://web.larioja.org/bor-portada/boranuncio?n=anu-572521) ilustra una publicación general relativa al municipio.
- La sede de contratación estatal es un servicio de contratación separado y no un tablón municipal; queda fuera del capture scope.

No se comprobó una réplica oficial del tablón alojada por la diputación ni una publicación municipal en un espejo dedicado adicional. No se estimaron fechas ni coordenadas ausentes.
