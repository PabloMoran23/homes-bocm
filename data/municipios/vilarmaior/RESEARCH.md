# Vilarmaior — INE 15091

Verificación de fuentes y captura en vivo: 2026-12-06.

## Tablón oficial y cobertura

- [Tablón de anuncios en castellano](https://sede.vilarmaior.es/sxc/es/informacion/tablon/index.html)
- [Taboleiro de anuncios en galego](https://sede.vilarmaior.es/sxc/gl/informacion/tablon/index.html)
- [Directorio oficial de sedes de la Diputación de A Coruña](https://entidadeslocais.dacoruna.gal/sxc/es)

El directorio provincial enlaza a `sede.vilarmaior.es`; el pie de la sede identifica
la plataforma de administración electrónica de la Diputación. Se compararon las
10 páginas de las versiones castellana y gallega: contienen los mismos 100
identificadores de documentos con rutas localizadas, así que no son colecciones
distintas. La sede enlaza además al [BOP de A Coruña](https://bop.dacoruna.gal/bopportal/inicio?lang=es)
y al perfil del contratante de la [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/).
El BOP general y ese servicio de contratación no son tablones municipales ni
archivos específicos del municipio, por lo que no se incorporan como fuentes.

La portada del tablón indica que presenta los 100 anuncios más recientes y que
se use el buscador para localizar otros. Se recorrieron las diez páginas públicas
enlazadas (`?page=1` a `?page=10`) y se abrieron sus 100 detalles oficiales. La
petición manual `?page=11` respondió HTTP 500; las páginas no enlazadas 12 a 15
repitieron la página 1. El buscador permite consultas, pero no ofrece un índice
exhaustivo navegable de todo el histórico; por tanto la captura devuelve los
registros recuperados con `truncated: true` y no afirma cobertura del histórico
anterior a los 100 más recientes. No se halló un segundo tablón o archivo
específico municipal en el directorio provincial.

## Captura y campos

Ejecución de `municipio.anuncios_runner.update` con `manifest._output_dir` en
`evidence/`: **100 anuncios**, 9 páginas adicionales (10 páginas en total) y
100 páginas de detalle visitadas; **110 respuestas HTML** guardadas junto al
JSONL y estado. Estado `complete: false`, `clicks: 9`; el límite de histórico
explicado arriba es la única limitación detectada en esta ejecución.

Los 100 anuncios tienen URL individual, título, categoría/departamento y fecha
explícita de publicación, entre **2023-12-04** y **2026-11-26**. Los 100 muestran
expediente y al menos un adjunto. Cuatro incluyen descripción en texto en la
página; el campo procedimiento no se publica como campo separado. Se conserva
la categoría original (Secretaría-intervención, Formación-empleo o Estadística)
y la captura queda `pendiente` de clasificación. Los avisos cubren materias
diversas; no se filtran categorías ni palabras clave. No se extraen fechas de los
nombres de archivo o del momento de captura.

Evidencia HTML y resultado local: `evidence/tablon-page-01.html` a
`tablon-page-10.html`, 100 `notice-*.html`, `evidence/anuncios.jsonl` y
`evidence/anuncios_state.json`.

## Planeamiento, licencias y programación

La sede contiene anuncios que pueden tratar materias urbanísticas, pero no se
verificó un feed municipal estructurado de proyectos o de actuaciones de
planeamiento en curso. La documentación oficial consultada identifica el PXOM
vigente, pero no constituye un inventario actualizable de proyectos; por ello
`proyectos.enabled` y `schedule.enabled` quedan desactivados. La captura de
anuncios sí conserva todas las publicaciones urbanísticas presentes en el
tablón. No se verificó un registro público de licencias concedidas (`licencias.enabled: false`).
`geocode.jitter_missing` permanece en `false`.

Fuentes de contexto: [procedimiento municipal de información urbanística](https://sede.vilarmaior.es/sxc/es/procedimientosytramites/tramites/Solicitudinformacionurbanistica_N)
y [documentación ambiental oficial de la Xunta sobre el PXOM](https://medioambiente.xunta.gal/busca-por-palabra-clave?_aaeKeyword_WAR_aae__spage=%2Fportlet_action%2Faae%2FdetalleProxecto%3Fid%3D995&_aaeKeyword_WAR_aae_accion=descarga&_aaeKeyword_WAR_aae_id=995&_aaeKeyword_WAR_aae_idCodigo=3886&p_p_cacheability=cacheLevelPage&p_p_col_count=1&p_p_col_id=column-2&p_p_id=aaeKeyword_WAR_aae&p_p_lifecycle=2&p_p_mode=view&p_p_state=normal).

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_vilarmaior -v` pasa (2 pruebas): preservación de una convocatoria de empleo no urbanística y recorrido/deduplicación de una lista con varias páginas. La captura real se ejecutó localmente mediante `municipio.anuncios_runner.update`; no se escribió en sitios externos, bases de datos ni servicios de publicación.
