# HTTP agent

Oye Test can run the Oye Corpus against any agent exposed over HTTP. The
connector is `oye.test.http_agent.HTTPAgent`. It uses only the standard
library, so no extra is needed, and the tests never touch the network.

## Request and response contract

Oye sends `POST <OYE_HTTP_URL>` with a JSON body:

```json
{"text": "ola q tal", "session_id": "oye-1234"}
```

The agent must answer with a JSON object and a 2xx status:

| Field | Required | Meaning |
|-------|----------|---------|
| `text` (or `reply`) | yes | The agent's answer, as a string. |
| `intent` | no | Detected intent name. |
| `confidence` | no | Number, default `0.0`. |
| `fallback` | no | Boolean, `true` when the agent did not understand. Default `false`. |

## Environment variables

| Variable | Meaning |
|----------|---------|
| `OYE_HTTP_URL` | Endpoint URL. Required unless `--url` is given. |
| `OYE_HTTP_TOKEN` | Optional. Sent as `Authorization: Bearer <token>`. |
| `OYE_HTTP_HEADERS` | Optional. JSON object with extra headers, for example `{"X-Key": "value"}`. |

If the URL is missing, or the headers are not a JSON object, the connector
fails with an `HTTPAgentConfigError` that explains what to set.

## Try it with curl

```bash
curl -s -X POST http://localhost:8000/ \
  -H "Content-Type: application/json" \
  -d '{"text": "ola q tal", "session_id": "demo"}'
```

## Minimal echo server

```python
import json
from http.server import BaseHTTPRequestHandler, HTTPServer


class Echo(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(length))
        body = json.dumps({"text": data["text"], "fallback": False}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)


HTTPServer(("127.0.0.1", 8000), Echo).serve_forever()
```

Then, in another terminal:

```bash
export OYE_HTTP_URL=http://127.0.0.1:8000/
oye run --agent http --limit 20
```

## CLI

`oye run --agent http` (see [cli.md](cli.md)) accepts `--url URL` (default:
`OYE_HTTP_URL`) and `--timeout SECONDS` (default: 30).

## Errors and retries

Failures raise `HTTPAgentError`. Status 429, 5xx, timeouts and connection
errors are retried: `HTTPAgent` takes `retries` (default `2`) and `backoff`
(default `1.0` seconds, growing linearly). Other 4xx statuses fail right away.
A response that is not a JSON object, or has no string `text`/`reply`, is also
an error.

## Costs

Running the corpus sends one request per phrase to your agent. Costs depend on
whatever you host behind the endpoint.
