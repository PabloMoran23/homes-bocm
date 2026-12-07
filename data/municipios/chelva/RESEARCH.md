# Chelva: fuentes oficiales y cobertura

## Tablón municipal

- Fuente principal: [Tablón de anuncios de la sede electrónica de Chelva](https://chelva.sedelectronica.es/board/).
- Página oficial revisada: [inicio de la sede](https://chelva.sedelectronica.es/info.0), que incorpora una lista destacada de avisos; esta lista es un subconjunto del tablón y no se usa como sustituto del listado completo.
- Plataforma: Gestiona (`chelva.sedelectronica.es`). Se activa el lector compartido sin filtros por materia, categoría ni fecha. La página examinada no ofrece control «Mostrar más», paginador ni enlace a archivo histórico. No se encontró una réplica municipal oficial adicional. El BOP de Valencia es un boletín provincial general, no un archivo dedicado de Chelva, por lo que queda fuera de esta captura.
- Captura en vivo: ejecutada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` en `evidence/`. Visitó 1 página del tablón; 0 clics de paginación; 6 filas únicas; `truncated=false`, estado `complete=true`. Evidencia conservada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- Categorías originales: 5 filas «Anuncios» y 1 «Urbanismo». Se conservaron también el título, expediente, procedimiento, descripción, URL de documento y fecha que publica la tabla. Las seis fechas explícitas de publicación son 2026-12-02 (1 aviso), 2026-11-11 (4 avisos) y 2025-12-22 (1 aviso). La fuente no mostró fechas de fin. Los enlaces del listado abren páginas oficiales de vista previa del documento (que exponen la copia PDF); se conserva esa URL estable de vista previa en cada registro.
- Los seis avisos se guardan como `pendiente` para clasificación posterior, sin reglas editoriales en este adaptador.

## Planeamiento y otros canales

- Se revisó la ficha oficial de [Planificación Chelva de VAERSA](https://desarrollo.vaersa.org/Planificacion/DetallePlanesMunicipio/382), con INE 46106. Informa «En tramitación» para el instrumento LOTUP y no expone en esa sección un inventario de proyectos urbanísticos con elementos capturables. La solicitud HTTP directa desde el entorno expiró; la ficha pública fue comprobada por su página oficial indexada.
- La Generalitat publicó el 2026-06-05 la resolución que ordena publicar la declaración ambiental y territorial estratégica del Plan General Estructural de Chelva ([DOGV, documento oficial](https://dogv.gva.es/datos/2026/06/05/pdf/dogv_2026_10378_es.pdf)). Es un hito documental, no un feed municipal de proyectos.
- Por falta de un feed fiable de proyectos urbanísticos, `proyectos.enabled` queda en `false`. Esto no desactiva el aviso `PUAM_ADENDA` capturado desde la categoría municipal «Urbanismo» del tablón. Licencias y agenda quedan desactivadas por falta de registros públicos verificados.
- El BOP de Valencia puede ser útil para localizar publicaciones legales de Chelva, por ejemplo [el anuncio municipal del presupuesto 2026](https://bop.dival.es/bop/downloads?anuncioNumReg=2026%2F00844&lang=es), pero es un boletín provincial general y no se incorpora al universo del tablón. La [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/) es otro servicio independiente, no una réplica del tablón municipal.

## Validación

Comando: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_chelva -v` — 3 pruebas correctas. Incluye un aviso no urbanístico con categoría/fecha y paginación Gestiona simulada en dos páginas, con deduplicación y comprobación de completitud.
