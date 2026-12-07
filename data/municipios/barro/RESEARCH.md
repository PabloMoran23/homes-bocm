# Barro — investigación de fuentes municipales

## Tablón de anuncios

- Fuente principal: [Taboleiro de anuncios de la sede electrónica de Barro](https://barro.sedelectronica.gal/board/), plataforma Gestiona (esPublico). El manifest activa `anuncios.enabled` y fija esta URL oficial. Se utiliza `municipio.gestiona_board.read_board`; el host termina en `.sedelectronica.gal`, así que no lo autodetecta la regla de hosts `.sedelectronica.es`.
- La portada oficial [Inicio](https://barro.sedelectronica.gal/info.0) enlaza al mismo taboleiro y muestra una selección reciente, no una lista adicional. La navegación del tablón no ofrece archivo público ni una categoría de históricos. La lectura completa ofrecida por «Máis» es la lista accesible que se captura.
- Se revisó la web municipal [Urbanismo](https://barro.es/urbanismo/) y su menú oficial; no se encontró un segundo tablón municipal. La web enlaza el mismo portal de transparencia de la sede. El perfil del contratante es un servicio separado y queda fuera de esta captura según el alcance definido.
- El BOPPO general y el DOG general no se incorporan como feeds: no son tablones municipales dedicados. La sede sí republica documentos del BOPPO dentro de su tablón y esas entradas se capturan allí.

## Captura en vivo y cobertura

Lectura realizada en `https://barro.sedelectronica.gal/board/`: 10 filas iniciales y una petición «Máis» (respuesta Wicket AJAX bajo el host oficial); total 11 anuncios únicos, 1 clic, `truncated=false`. Las páginas consultadas y sus respuestas se conservan en `evidence/barro_board_page_00.html`, `evidence/barro_board_page_01.xml` y `evidence/barro_board_pages.json`. Incluye anuncios de empleo público, avisos generales, bandos y una licitación municipal, sin filtros. El lector conserva título, expediente, procedimiento, categoría, descripción, fecha de publicación, UUID de documento y URL oficial de vista previa. Las 11 filas tienen fecha de publicación explícita; las fechas disponibles son 2025-01-15, 2025-12-11, 2026-11-24, 2026-11-26, 2026-11-27, 2026-11-30, 2026-12-01 y 2026-12-04. No hay fechas de fin en las filas. La vista previa oficial enlazada por cada UUID muestra el documento PDF; la salida del lector mantiene la URL de esa vista previa. Los registros nuevos quedan pendientes de clasificación mediante el pipeline compartido.

La respuesta viva y salida producida por `anuncios_runner.update` se conserva en `evidence/` junto a este lote: 11 filas, 1 clic, estado completo y todas las clases `pendiente`. La plataforma no expone en la lista un archivo histórico; por tanto, no se afirma cobertura de anuncios retirados que no estén disponibles en el tablón público actual. No hubo errores de página ni topes de lectura.

## Planeamiento, licencias y otros feeds

- [Urbanismo municipal](https://barro.es/urbanismo/) declara que el PXOM se aprobó definitivamente en marzo de 2003, pero no ofrece documentos, expedientes activos ni un índice actualizado de modificaciones. La [ficha de la Axencia de Protección da Legalidade Urbanística](https://axenciaurbanistica.xunta.gal/gl/barro) identifica «PXOM 23/05/2003» y enlaza documentación de adhesión a la Axencia; no es un inventario de proyectos o expedientes municipales. Por no existir un feed fiable de planificación actualizado se configura `proyectos.enabled: false` y no se inventan registros.
- No se verificó un registro público de licencias concedidas: `licencias.enabled: false`.
- No se verificó un calendario municipal normalizado: `schedule.enabled: false`.

Fuentes consultadas el 2026-12-07. Las páginas de origen pueden cambiar; la cobertura descrita corresponde a la lectura viva conservada para este lote.
