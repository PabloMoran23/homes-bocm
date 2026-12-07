# Villanueva de Tapia: fuentes y captura

## Anuncios municipales

- **Fuente primaria:** tablón oficial de la sede electrónica Gestiona, [`https://villanuevadetapia.sedelectronica.es/board/`](https://villanuevadetapia.sedelectronica.es/board/).
- **Página de entrada y enlace visible al tablón:** [`https://villanuevadetapia.sedelectronica.es/info.0`](https://villanuevadetapia.sedelectronica.es/info.0).
- La sede municipal identifica expresamente su sección «Tablón de anuncios». El tablón es un listado Gestiona y se configura con el lector compartido (`anuncios.enabled: true` y `anuncios.board_url`). Ese lector sigue el mecanismo Wicket «Mostrar más» hasta el final y no filtra por materia, categoría ni fecha.
- Las búsquedas de espejos oficiales municipales y de un archivo dedicado en Diputación no localizaron otro listado de Villanueva de Tapia. El BOPMA es el boletín general de toda la provincia, no un espejo municipal dedicado. Se deja como enlace útil: [`https://www.bopmalaga.es/`](https://www.bopmalaga.es/). No forma parte de este conjunto de anuncios.

## Captura en vivo

Ejecución el **2026-12-06** mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`:

- Resultado: `status=ok`, **3 anuncios**, **0 clics de paginación**, `truncated=false`; el estado guardado marca `complete=true`.
- Páginas de listado: se visitó una página del tablón (`/board/`). No tenía control «Mostrar más». No se consultó `?page=N`, que no es el mecanismo de paginación Gestiona.
- Para conservar la evidencia y verificar las referencias se guardaron el HTML del tablón, los tres HTML de vista previa y las respuestas de los enlaces «Descargar una copia» en `evidence/`. Las respuestas a esos enlaces sin sesión devolvieron una página HTML genérica; por ello no se registran como adjuntos descargables verificados. El tablón sí entrega una URL pública estable de vista previa para cada aviso.
- Los tres avisos tenían título, fecha de publicación explícita, expediente, categoría (`Anuncios`), procedimiento y descripción. Ninguno proporcionaba fecha de fin. Los enlaces de vista previa son absolutos HTTPS. Los registros quedaron con `clase=pendiente` para la clasificación compartida posterior.

| Fecha de publicación | Título | Expediente | Procedimiento |
| --- | --- | --- | --- |
| 2026-12-01 | Anuncio convocatoria sesión extraordinaria y urgente del Ayuntamiento Pleno de 2 de diciembre de 2026 | 527/2026 | Procedimiento Genérico |
| 2026-10-19 | Edicto autorización campaña sacrificio cerdos con destino al consumo familiar 2026-2027 | 379/2026 | Procedimiento Genérico |
| 2026-09-02 | Anuncio próxima oferta enviada SAE -UN-A (1) peones limpieza dependencias | 318/2022 | Planificación y Ordenación de Personal |

La lectura completa significa que se llegó al final del listado público que la sede ofreció durante esta captura. No implica un archivo histórico: no se encontró un archivo separado de anuncios retirados. La sede puede cambiar el contenido entre capturas.

## Planeamiento y otras fuentes

- No se verificó un inventario municipal completo y mantenido de expedientes de planeamiento; por eso `proyectos.enabled=false`. La publicación de una modificación puntual de las Normas Subsidiarias en el BOJA es documentación oficial de un expediente concreto, no un feed municipal completo: [`BOJA 2018, anuncio de publicación del instrumento`](https://www.juntadeandalucia.es/boja/2018/12/76).
- Como referencia oficial relacionada existe el portal andaluz de resoluciones de evaluación ambiental de planeamiento, con una resolución identificada para Villanueva de Tapia: [`búsqueda/resultados DAEPU`](https://www.juntadeandalucia.es/medioambiente/daepu/?page=67&size=25). No se verificó que esa página constituya una fuente exhaustiva de publicaciones municipales, por lo que no se incorpora como salida ordinaria de proyectos.
- Las publicaciones del municipio que aparezcan en el BOPMA general, BOJA u otros diarios no se mezclan en la captura del tablón; se pueden consultar en esos servicios oficiales. Tampoco se captura el servicio independiente de contratación.
- `licencias.enabled=false`: no se verificó un registro público y fiable de licencias municipales. `schedule.enabled=false`; `geocode.jitter_missing=false`.

## Validación local

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_villanueva_de_tapia` ejecuta dos pruebas: conserva metadatos de un aviso no urbanístico y sigue una segunda página Wicket en un tablón de varias páginas.
