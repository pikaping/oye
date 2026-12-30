# Notes

## Ideas
- Docs: links from `docs/` to files outside it (`../corpus/SCHEMA.md`, `../NOTES.md`, notebooks) only log at info level in `mkdocs.yml`; replace them with absolute GitHub URLs once the repo URL is in `pyproject.toml` `project.urls`.
- El conector Dialogflow CX de `oye/test/` se reutilizará en el hito "Conector Dialogflow CX" (2027-03-08); conviene no duplicarlo.
- El entorno de la sesión no trae `pyyaml` y `pytest` falla en la recolección de `tests/test_ci_corpus_workflow.py`; instalar `pip install -e .[dev]` al preparar el entorno.

## Pendiente del autor

- Mover `ci/ISSUE_TEMPLATE/` a `.github/ISSUE_TEMPLATE/`.
- Mover `ci/corpus-validate.yml` a `.github/workflows/`.
- Mover `ci/docs.yml` a `.github/workflows/` y activar GitHub Pages (Settings > Pages > Source: GitHub Actions). Para ver la documentación en local: `pip install -e ".[docs]" && mkdocs serve` (http://127.0.0.1:8000).
- Probar `notebooks/oye_corpus_dialogflow_cx.ipynb` contra un agente Dialogflow CX real (ver `docs/dialogflow-cx.md`) y, si se quiere, publicarlo en Colab. Las sesiones diarias no llaman a servicios reales.
- Prueba manual del conector Dialogflow CX contra un agente real (no ejecutada por las sesiones diarias): `pip install "oye[dialogflow]"`; `gcloud auth application-default login` (o `GOOGLE_APPLICATION_CREDENTIALS`); `export GOOGLE_CLOUD_PROJECT=... DIALOGFLOW_CX_LOCATION=... DIALOGFLOW_CX_AGENT_ID=...` (opcional `DIALOGFLOW_CX_ENVIRONMENT`); `oye run --agent dialogflow --language es --environment <ENV> corpus/data/ --output report.md`. Comprobar que el informe sale sin `DialogflowCXError`, y probar un id de agente falso (debe dar `NotFound`). Ver `docs/dialogflow-cx.md`.
- Prueba manual del simulador Gemini (no ejecutada por las sesiones diarias): `pip install "oye[gemini]"`; `GEMINI_API_KEY=... oye test --simulate --simulator gemini`; revisar la salida y el JSONL guardado. Ver `docs/multiturn.md`.
- Ejecutar `python -m oye.generate --generator gemini` con una clave real (ver `docs/gemini-variants.md`) y revisar a mano la salida antes de añadirla a `corpus/data/`.
- Crear y subir la etiqueta `corpus-v0.3`: `git tag -a corpus-v0.3 -m "Oye Corpus v0.3" && git push origin corpus-v0.3` (pasos de empaquetado y checksum en `docs/corpus-release.md`).
- Publicar el corpus v0.3 en Hugging Face solo cuando se apruebe ese hito (Publicación en Hugging Face, requiere aprobación); hasta entonces no se sube nada.
