# Notes

## Ideas

- El conector Dialogflow CX de `oye/test/` se reutilizará en el hito "Conector Dialogflow CX" (2027-03-08); conviene no duplicarlo.
- El entorno de la sesión no trae `pyyaml` y `pytest` falla en la recolección de `tests/test_ci_corpus_workflow.py`; instalar `pip install -e .[dev]` al preparar el entorno.
- Documentar `python -m corpus.stats` en `docs/cli.md`.

## Pendiente del autor

- Mover `ci/ISSUE_TEMPLATE/` a `.github/ISSUE_TEMPLATE/`.
- Mover `ci/corpus-validate.yml` a `.github/workflows/`.
- Probar `notebooks/oye_corpus_dialogflow_cx.ipynb` contra un agente Dialogflow CX real (ver `docs/dialogflow-cx.md`) y, si se quiere, publicarlo en Colab. Las sesiones diarias no llaman a servicios reales.
- Ejecutar `python -m oye.generate --generator gemini` con una clave real (ver `docs/gemini-variants.md`) y revisar a mano la salida antes de añadirla a `corpus/data/`.
- Crear y subir la etiqueta `corpus-v0.3`: `git tag -a corpus-v0.3 -m "Oye Corpus v0.3" && git push origin corpus-v0.3` (pasos de empaquetado y checksum en `docs/corpus-release.md`).
- Publicar el corpus v0.3 en Hugging Face solo cuando se apruebe ese hito (Publicación en Hugging Face, requiere aprobación); hasta entonces no se sube nada.
