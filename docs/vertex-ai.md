# Vertex AI

Oye Test can run the Oye Corpus against a Gemini model on Vertex AI, with
conversation history kept per session. The connector is
`oye.test.vertex_ai.VertexAIAgent`. The tests use mocks and need no
credentials; you only need them to run against the real service.

## Install

The SDK (`google-genai`, used in Vertex mode) is an optional extra:

```bash
pip install "oye[vertex]"
```

## Enable the API

```bash
gcloud services enable aiplatform.googleapis.com --project YOUR_PROJECT_ID
```

## Authenticate (ADC)

For local use, run:

```bash
gcloud auth application-default login
```

When `GOOGLE_APPLICATION_CREDENTIALS` is not set, the connector uses
Application Default Credentials (ADC). If none are found it fails with a
`VertexAIConfigError` explaining both options. For automation, use a service
account key file and keep it out of git.

## IAM

The identity you authenticate with needs permission to call models on Vertex AI.
The predefined role Vertex AI User (`roles/aiplatform.user`) is enough. A
permission error is reported as a `VertexAIError` that points to the
credentials and IAM roles.

## Environment variables

| Variable | Meaning |
|----------|---------|
| `GOOGLE_CLOUD_PROJECT` | Google Cloud project id. Required. |
| `VERTEX_AI_MODEL` | Model name, for example `gemini-2.0-flash`. Required. |
| `VERTEX_AI_LOCATION` | Optional. Region, default `us-central1`. |
| `VERTEX_AI_SYSTEM_PROMPT` | Optional. System instruction for the agent. |
| `GOOGLE_APPLICATION_CREDENTIALS` | Optional. Path to a service account key file; if unset, ADC is used. |

```bash
export GOOGLE_CLOUD_PROJECT=my-project
export VERTEX_AI_MODEL=gemini-2.0-flash
oye run --agent vertex --limit 20
```

## CLI

`oye run --agent vertex` and `oye test --agent vertex` (see [cli.md](cli.md))
reject `--url`, `--timeout`, `--language` and `--environment`.

## Errors and retries

Transient errors (429, 500, 503, 504, `ServiceUnavailable`, `DeadlineExceeded`,
`ResourceExhausted`) are retried: `retries` (default `2`) and `backoff`
(default `1.0` seconds, growing linearly). Other errors raise `VertexAIError`
right away, and a failed request leaves the session history unchanged.

## Costs

Running the corpus sends one request per phrase to the model. See the official
[Vertex AI pricing page](https://cloud.google.com/vertex-ai/generative-ai/pricing)
for current prices.
