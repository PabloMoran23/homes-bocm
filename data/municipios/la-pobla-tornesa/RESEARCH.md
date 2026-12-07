# la Pobla Tornesa — INE 12094

Investigación y captura pública verificadas el 6 de diciembre de 2026.

## Tablón oficial y cobertura

- [Sede electrónica municipal](https://lapoblatornesa.sedelectronica.es/info.0), enlazada desde el [portal municipal](https://lapoblatornesa.es/).
- [Tablón de anuncios Gestiona](https://lapoblatornesa.sedelectronica.es/board/), respuesta HTTP 200 y acceso anónimo de solo lectura.
- La página muestra la tabla oficial completa y no ofrece enlace de archivo, paginador ni control «Mostrar más» en la lectura comprobada. La sede también enlaza el mismo tablón desde Inicio. No se halló un segundo tablón municipal o réplica dedicada. La página Noticias municipal es un canal de actualidad y no se trata como boletín oficial. El BOP general y el perfil de contratante separado quedan fuera del alcance indicado.

La captura real mediante `municipio.anuncios_runner.update` terminó con `status: ok`, **1 aviso**, 1 página visitada (0 clics) y `truncated: false`. Documento: «11.1.VP_2025_135_DOGV_Castellano_firmado»; expediente `966/2026`; procedimiento «Certificados o Informes Urbanísticos»; categoría «Anuncios»; descripción: «Información pública de la Concesión Demanial en Vía Pecuaria en el término municipal de Pobla Tornesa (Castellón) Expediente VP_2025_135»; fecha de publicación **2026-11-26**. El documento enlazado por la fila es https://lapoblatornesa.sedelectronica.es/preview-document/76feecab-e9b3-493b-a042-527cc6a667c6. No se muestra fecha de fin.

El aviso demuestra una entrada urbanística; la prueba automatizada adicional incluye una convocatoria de empleo para verificar que el lector compartido conserva avisos ajenos a urbanismo. La prueba de paginación simula dos páginas Wicket porque el tablón vivo de esta captura tenía una sola página.

## Planeamiento / proyectos

El [listado de planificación de la Generalitat](https://prevencionincendiosgva.es/Planificacion/LOTUPList) incluye Pobla Tornesa (la) como aprobada y enlaza documentación, pero es una ficha de planificación municipal estática, no un registro de proyectos/actuaciones que publique expedientes de interés para la captura de proyectos. La [ficha de detalle](https://desarrollo.vaersa.org/Planificacion/DetallePlanesMunicipio/226) está en un host de desarrollo y no se usa como fuente productiva. La web y sede municipales no presentan un inventario abierto de proyectos urbanísticos. Por ello `proyectos.enabled: false`; no se generan proyectos sintéticos a partir de un catálogo o del aviso del tablón. Licencias, agenda y geocodificación faltante permanecen desactivadas.

## Validación y evidencia

- `python -m unittest municipio.test_la_pobla_tornesa`: dos pruebas pasan; cubren conservación de aviso no urbanístico y recorrido de paginación Gestiona simulado.
- Captura en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`, generada en local mediante `municipio.anuncios_runner.update` con `manifest._output_dir` en `evidence/`.
- No se consultaron APIs autenticadas ni se hicieron escrituras externas.
