# La Torre de Esteban Hambrán

## Fuentes consultadas

- Tablón oficial de la Sede Electrónica municipal (Gestiona): <https://latorredestebanhambran.sedelectronica.es/board/>. Enlace a la sede desde la web municipal: <https://www.latorredestebanhambran.es/>. Se usa el lector común `municipio.gestiona_board`, que extrae todas las filas visibles, conserva la categoría/procedimiento originales y sigue el control “Mostrar más” si aparece. No se filtra por tema, categoría ni fecha.
- Web municipal, apartado de noticias: <https://www.latorredestebanhambran.es/noticias/>. Tiene publicaciones editoriales y categorías como Empleo y Urbanismo, pero no se presenta como un tablón o archivo oficial íntegro de anuncios. Se deja como enlace útil, fuera de la captura para evitar confundir noticias selectivas con publicaciones del tablón.
- El Boletín Oficial de la Provincia de Toledo (BOP) publica anuncios del Ayuntamiento, pero su archivo general es un boletín provincial, no un espejo dedicado exclusivamente al municipio. No se incorpora como fuente de captura. Ejemplo documental: <https://bop.diputoledo.es/webEbop/DocGet?id=25060826%3B0&insert_number=2822&insert_year=2025#page=1>.
- La web municipal ofrece las categorías Urbanismo y Documentos, pero no se verificó en ellas un inventario municipal íntegro y vigente de instrumentos o expedientes de planeamiento que permita alimentar el flujo normal de proyectos. Por ello `proyectos.enabled: false`; la cobertura de asuntos urbanísticos se limita a los anuncios expuestos en el tablón. `licencias.enabled: false` y `schedule.enabled: false`.

## Captura y cobertura observada

Captura pública de solo lectura ejecutada mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/` el 2026-12-06. Resultado: `status=ok`, 11 avisos, `clicks=0`, `truncated=false`, estado `complete=true`. El tablón respondió por HTTPS y mostró filas directamente; en la respuesta no apareció el control de paginación “Mostrar más”. El lector común seguirá ese control en futuras capturas si el sitio ofrece más resultados.

La captura cubre todas las filas que el tablón oficial expuso en esa lectura: anuncios de empleo, presupuesto, subvención, anuncios generales y cinco documentos de ordenanzas/reglamentos. Hay documentos de distintas materias, así como registros antiguos; ninguno se descartó por fecha o asunto. Las categorías/procedimientos de origen se conservaron cuando el tablón los ofrece.

Los campos de fecha de publicación documentados por el tablón abarcan del **2012-07-06** al **2026-11-25**. Los elementos capturados ofrecen título, enlace oficial de vista previa y, según fila, expediente, procedimiento, categoría, descripción y fecha. No se inventan fecha de fin ni datos ausentes. No se comprobó una fuente municipal adicional de tablón o archivo electrónico dedicado.

La salida local de evidencia está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. La captura fue completa respecto del listado que la sede expuso en esa respuesta; no permite afirmar que la sede conserve en este listado anuncios retirados o un archivo histórico separado.

## Validación

Comando: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_la_torre_de_esteban_hambran`.

Las pruebas validan que un aviso no urbanístico se conserva y que la lectura sigue una segunda página, suma el anuncio nuevo y deduplica uno repetido.
