# Malgrat de Mar — 08110

Official live planning inventory verified 2026-11-07 HTTP200:
https://www.ajmalgrat.cat/informacio-oficial/urbanisme-i-obra-publica/poum
Actual article-item entries for named modifications, agreements, partial/special
plans and reparcelling. Dynamic pagination follows current seven pages, fails if
more than20 needed; no fixed news seeds. Consolidated generic regulation/resource
pages are excluded. A hearing deadline in the title is not an approval date.
Partial inventory scoped by concrete planning titles; documents/other resources
are excluded. No licence forms become records.

Geometry research: municipal index links interactive Mapa Urbanístic, protected
assets and changes viewers; these display classification/zoning/sectors, but no
verified per-record vector join is extracted. No geometry or dates invented;
publication_ready false, schedules/licences/jitter disabled. Live extraction and
regression evidence stored under task artifacts/malgrat-de-mar.

If www.ajmalgrat.cat does not complete TLS, times out or is unreachable, the
adapter reads the official RPUC `consulta/basica` register for INE 08110 and keeps
only instruments whose `municipi` is Malgrat de Mar. Regional rows from other
towns in the same payload are dropped. HTTP errors and a catalogue that responds
without matching projects still fail; they do not switch to RPUC. INE 08110 is
Malgrat de Mar.
