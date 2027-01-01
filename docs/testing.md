# Testing Oye

Run the whole suite with plain `pytest`. It needs no credentials and no network.

## Why no credentials are needed

- `FakeAgent` stands in for a real conversational agent.
- The fake user simulator replaces Gemini in multi-turn runs.
- SDK mocks replace the Dialogflow CX and Gemini clients in the tests of the real implementations.

Real implementations only activate when their credential exists in the environment, and no test sets one.

## Integration suites

- `tests/test_cli_e2e.py`: runs the `oye` CLI as a real subprocess against the fake agent.
- `tests/test_integration_test_flow.py`: the `oye test` flow as a subprocess: results, compare and `--fail-under`.
- `tests/test_integration_simulate.py`: `oye test --simulate` multi-turn conversations with the fake simulator and fake agent.
- `tests/test_integration_dialogflow.py`: `oye run --agent dialogflow` with a mocked Dialogflow CX SDK.
- `tests/test_integration_generate.py`: generated batches pass `oye validate` end to end.

## Manual tests with real services

Tests against real services (Dialogflow CX, Gemini) are manual and never part of `pytest`. See the "Pendiente del autor" section of [NOTES.md](https://github.com/pikaping/oye/blob/main/NOTES.md) for the exact steps, and [Dialogflow CX](dialogflow-cx.md), [Vertex AI](vertex-ai.md), [HTTP agent](http-agent.md) and [Gemini variants](gemini-variants.md) for configuration.
