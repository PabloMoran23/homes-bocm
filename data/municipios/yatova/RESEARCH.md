# Yátova — INE 46261

## Tablón oficial y cobertura

- Fuente capturada: [Tablón de anuncios de la sede electrónica de Yátova](https://yatova.sedelectronica.es/board/).
- La sede municipal es Gestiona (`yatova.sedelectronica.es`); `anuncios.enabled` está activado y el lector compartido `municipio.gestiona_board` recoge el tablón entero, sin filtros por tema, categoría o fecha.
- La página pública observada muestra el filtro «Mostrando: Todos», un buscador y una tabla de anuncios. No expone control de paginación ni un enlace de archivo público. La ejecución llegó al final de la lista en una página, sin llamadas AJAX adicionales. No se encontró una réplica municipal específica en la Diputación.
- La captura viva del 6 de diciembre de 2026 devolvió 6 anuncios, `clicks: 0`, `truncated: false` y `complete: true`. Fechas de publicación explícitas: 2026-10-13, 2026-11-28, 2026-12-01, 2026-12-02 (dos registros) y 2026-12-03. El tablón expone título, expediente, procedimiento, categoría, descripción, fecha de publicación y enlace de vista previa al documento.
- Evidencia local guardada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` por `municipio.anuncios_runner.update`.

Los seis registros visibles incluyen ayudas empresariales, agrícolas y de natalidad, modificación presupuestaria, convocatoria de concurso musical y otro anuncio municipal. Se preservan las categorías y procedimientos originales y quedan como `pendiente` para clasificación posterior.

## Fuentes relacionadas y límites

- La sede enlaza al [Boletín Oficial de la Provincia de Valencia](https://bop.dival.es/). El BOP general se deja fuera porque no es el tablón municipal ni un archivo dedicado a Yátova. Se menciona como fuente útil para consultar publicaciones provinciales, pero no se considera un hueco de esta captura.
- Existe una [sede de la Mancomunitat Hoya de Buñol-Chiva](https://mclahoya.sede.dival.es/default.aspx), alojada bajo el dominio de la Diputación. Es el tablón de la Mancomunitat y no una réplica dedicada del tablón del Ayuntamiento de Yátova; por tanto, no se mezcla en la captura municipal.
- La [Generalitat Valenciana publica capas de planeamiento](https://dadesobertes.gva.es/es/dataset/planeamiento-urbanistico-de-la-comunitat-valenciana-clasificacion-urbanistica) y ofrece el [Registro Autonómico de Instrumentos de Planeamiento](https://politicaterritorial.gva.es/es/web/urbanismo/registro-autonomico-de-instrumentos-de-planeamiento-urbanistico). La capa cartográfica es informativa y no constituye un inventario de actuaciones o expedientes municipales. No se verificó un feed fiable de proyectos de planeamiento de Yátova para producir registros de proyectos; `proyectos.enabled` permanece desactivado. El portal ofrece trámites para solicitar licencias, no un registro público de licencias concedidas; `licencias.enabled` permanece desactivado.
- Sin cobertura de archivos históricos no expuestos en el tablón vivo. No se infieren fechas, coordenadas ni metadatos ausentes.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_yatova` pasó (1 test). La prueba usa páginas simuladas deterministas para verificar un aviso de empleo (no urbanismo), metadatos explícitos, enlace documental y avance a una segunda página del lector Gestiona.
