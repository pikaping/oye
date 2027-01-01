# Oye · Roadmap

Un hito por semana. La semana empieza el lunes indicado.

## Fase 1 · Oye Corpus
- [x] 2026-11-30 · Repo: README con el lema, licencia Apache 2.0, CONTRIBUTING, estructura de carpetas
- [x] 2026-12-07 · Formato JSONL del corpus (frase, intención, región, rasgos) + primeras 100 frases
- [x] 2026-12-14 · Esquema de etiquetado + plantilla de issue para aportar frases
- [x] 2026-12-21 · Validador de formato y duplicados
- [x] 2026-12-28 · Validación del corpus en CI para cada PR
- [x] 2027-01-04 · Controles de calidad en el validador (rasgo coloquial, un tercio con `typo`, "¿" opcional) + reescritura de frases sintéticas que no cumplan
- [x] 2027-01-11 · Campo de región + 300 frases
- [x] 2027-01-18 · Notebook: Oye Corpus contra un agente Dialogflow CX
- [x] 2027-01-25 · Generador de variantes con Gemini (marcadas como sintéticas)
- [x] 2027-01-25 · Comando `oye` en pyproject (`oye validate`, `oye run --agent fake|dialogflow`) que reutiliza el runner y el informe por región/intención/rasgo, con salida JSON (propuesto: el runner y el conector existen pero no hay punto de entrada CLI para usarlos)
- [x] 2027-01-25 · Validador: tratar la ñ como letra distinta en la normalización de duplicados y añadir tests de falsos positivos (propuesto: deuda anotada en NOTES.md, `año` y `ano` se marcan como casi duplicados)
- [x] 2027-02-01 · Guía y script de anonimización
- [x] 2027-02-08 · Esquema v0.2 + documentación en inglés
- [x] 2027-02-08 · Robustez de `oye run` y del generador: avisar si el directorio no tiene *.jsonl, corregir que el generador fake no marque `typo` con texto que empieza por `¿`, y test del recorte de cuota `typo` en `generate_batch` (propuesto: tres deudas anotadas en NOTES.md Ideas, todas pequeñas y que afectan a la experiencia de desarrollador)
- [x] 2027-02-08 · `oye run --fail-under <tasa>` con código de salida distinto de cero cuando la tasa de aciertos queda por debajo del umbral (propuesto: sin él el CLI no sirve como puerta de calidad en CI, que es el uso principal de Oye Test)
- [x] 2027-02-08 · Recalibrar las reglas de calidad con los datos de estilo real: minúsculas iniciales no obligatorias en el rasgo `typo`, longitud mediana de ~6 palabras, y documentarlo en el esquema (propuesto: NOTES.md Ideas indica que ~80 % de los mensajes reales empiezan en mayúscula y la mediana es de 6 palabras, lo que choca con parte de las reglas actuales)
- [ ] 2027-02-15 · Publicación en Hugging Face + tarjeta del dataset (requiere aprobación: cuenta de Hugging Face)
- [x] 2027-02-22 · Release Oye Corpus v0.3

## Fase 2 · Oye Test
- [x] 2027-03-01 · Paquete `oye`: consolidar empaquetado y cobertura (el CLI `validate`/`run`/`anonymize` ya existe): `py.typed`, versión única, subcomando `oye stats` (reutiliza `corpus.stats`), documentar todos los subcomandos en `docs/cli.md` y tests de extremo a extremo del punto de entrada (propuesto: el hito original se solapaba con el CLI ya hecho)
- [x] 2027-03-08 · Conector Dialogflow CX
- [x] 2027-03-15 · `oye test` ejecuta el corpus y guarda resultados
- [x] 2027-03-22 · Informe de resultados en HTML
- [x] 2027-03-29 · Conversaciones multiturno simuladas con Gemini
- [x] 2027-04-05 · Robustez de `oye test` tras el multiturno: avisar (o soportar) cuando `--simulate` ignora `--format`, `--fail-under` y `--compare`, y cuando `--simulator` se usa sin `--simulate`; evitar que dos ejecuciones en el mismo segundo sobrescriban el fichero de resultados (propuesto: dos deudas anotadas en NOTES.md Ideas que afectan al uso del CLI como puerta de calidad en CI)
- [x] 2027-04-05 · Limpieza menor de Oye Test: extraer el helper `delta` duplicado entre `render_comparison` y `html_report._delta` a `oye/test/compare.py`, y documentar `python -m corpus.stats` en `docs/cli.md` (propuesto: deuda anotada en NOTES.md Ideas)
- [x] 2027-04-05 · Tests de integración
- [x] 2027-04-12 · Web de documentación + quickstart de 5 minutos
- [x] 2027-04-19 · Mejoras a partir de issues abiertos
- [x] 2027-04-26 · Conector genérico HTTP / Vertex AI
- [ ] 2027-04-26 · Reintentos y errores compartidos por los conectores: extraer el backoff y el mapeo de errores duplicados en los conectores Dialogflow CX, HTTP y Vertex AI a un único helper en `oye/test/`, con tests con reloj falso y sin red (propuesto: deuda anotada en NOTES.md Ideas; conviene resolverla antes de añadir el conector de Genkit y el evaluador LLM-as-judge, que la necesitarán)
- [ ] 2027-05-03 · Plugin de Oye para Genkit (npm)
- [ ] 2027-05-10 · Acción de GitHub de Oye + evaluador LLM-as-judge
- [ ] 2027-05-17 · Good first issues + CONTRIBUTING en inglés
- [ ] 2027-05-24 · Release Oye Test 1.0 (PyPI y npm) (requiere aprobación: PyPI y npm)
- [ ] 2027-05-31 · Roadmap público actualizado

## Fase 3 · Oye Watch
- [ ] 2027-06-07 · Esqueleto de Oye Watch + formato de logs
- [ ] 2027-06-14 · Detector de bucles
- [ ] 2027-06-21 · Clasificador de frustración + anonimizador
- [ ] 2027-06-28 · Detector de derivación a humano
- [ ] 2027-07-05 · Importador desde BigQuery
- [ ] 2027-07-12 · Exportar frases fallidas a Oye Corpus
- [ ] 2027-07-19 · Informe semanal automático
- [ ] 2027-07-26 · Mejoras de rendimiento
- [ ] 2027-08-02 · Release Oye Watch 0.5
- [ ] 2027-08-09 · Corregir issues abiertos
- [ ] 2027-08-16 · Mejoras de documentación
- [ ] 2027-08-23 · Ampliar Oye Corpus con frases de Oye Watch
- [ ] 2027-08-30 · Release Oye Watch 1.0

## Fase 4 · Oye Starter
- [ ] 2027-09-06 · Plantilla con Agent Development Kit
- [ ] 2027-09-13 · Módulo de derivación a humano
- [ ] 2027-09-20 · Estrategias de fallback
- [ ] 2027-09-27 · Guía de estilo en el prompt del sistema
- [ ] 2027-10-04 · Integración Oye Test + ADK en CI
- [ ] 2027-10-11 · Despliegue en Cloud Run
- [ ] 2027-10-18 · Ejemplos: reservas, soporte, FAQ
- [ ] 2027-10-25 · Release Oye Starter 1.0
- [ ] 2027-11-01 · Rediseño de la web de documentación

## Fase 5 · Oye 1.0
- [ ] 2027-11-08 · Release conjunta Oye 1.0
- [ ] 2027-11-15 · Página de contribuidores
- [ ] 2027-11-22 · Roadmap 2028
- [ ] 2027-11-29 · Changelog anual
