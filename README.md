# AI Ticket Analyzer

[![CI](https://github.com/karthik-al1uri/ai-ticket-analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/karthik-al1uri/ai-ticket-analyzer/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11-blue)
![Amazon Bedrock](https://img.shields.io/badge/Amazon%20Bedrock-Claude-FF9900)
![Docker](https://img.shields.io/badge/docker-ready-2496ED)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

This Flask service triages customer support tickets with Claude on Amazon Bedrock. For each ticket it returns a one-sentence summary, an urgency level, a category, the customer's sentiment and a recommended next action for the agent. You can use it from a web form, call it from a JSON API, or send up to 20 tickets at once to the batch endpoint, which processes them concurrently. The ticket text is wrapped in delimiters, and the prompt tells the model to treat it only as data, which guards against prompt injection. The service extracts the JSON from the model's reply and maps each field onto a fixed set of values, so the API always returns a predictable schema. The tests mock Bedrock, so you don't need an AWS account to run them.

## API

| Method | Path | |
| --- | --- | --- |
| `POST` | `/api/analyze` | Analyze one ticket (also served at `/analyze-ticket`) |
| `POST` | `/api/analyze/batch` | Analyze up to 20 tickets concurrently, with urgency counts |
| `GET` | `/` | Web form |
| `GET` | `/health` | Liveness check (used by the Docker `HEALTHCHECK`) |
| `GET` | `/config` | Active region and model ID |

```bash
curl -X POST localhost:8000/api/analyze -H 'Content-Type: application/json' \
  -d '{"title": "Card payments failing", "description": "Visa payments return error 502 for many customers since yesterday. This is costing us sales!"}'
```
```json
{
  "summary": "Visa card payments have failed with error 502 for multiple customers since yesterday.",
  "urgency": "High",
  "category": "Billing",
  "sentiment": "Negative",
  "recommended_action": "Escalate to the payments on-call engineer and check the gateway logs for 502 responses."
}
```

Batch: send `{"tickets": [{"title": ..., "description": ...}, ...]}`. The response contains `results`, which keeps the input order, and `summary`, which has `total`, `High`, `Medium`, `Low` and `failed`. Invalid tickets in a batch return an `error` entry instead of failing the whole request. A single invalid ticket gets HTTP 400, and an unreachable Bedrock gets HTTP 502.

## Design

```
client ──► Flask app factory (app/main.py)
             ├─ validation: required fields, length limits, batch size ≤ 20
             ├─ ThreadPoolExecutor for batch requests
             └─► bedrock.analyze_ticket()  (app/bedrock.py)
                   ├─ prompt with the ticket fenced in <ticket> tags
                   ├─ invoke_model on Bedrock (Claude, temperature 0.2)
                   └─ JSON extraction + mapping onto allowed values → fixed response schema
```

| Field | Values |
| --- | --- |
| `urgency` | Low, Medium, High (Unknown if the model returns anything else) |
| `category` | Billing, Technical, Account, Feature Request, Other |
| `sentiment` | Positive, Neutral, Negative (Unknown otherwise) |

## Setup

You need Python 3.11+ and an AWS account with Bedrock access to an Anthropic Claude model.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env              # AWS credentials, region, model ID
python app/main.py                # http://localhost:8000
```

Docker (served by gunicorn):

```bash
docker build -t ai-ticket-analyzer .
docker run --env-file .env -p 8000:8000 ai-ticket-analyzer
```

| Variable | Default |
| --- | --- |
| `AWS_REGION` | `us-east-1` |
| `BEDROCK_MODEL_ID` | `anthropic.claude-3-haiku-20240307-v1:0` |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` | standard boto3 credentials, or an IAM role |

## Repository layout

```
app/main.py      Flask app factory, routes, validation, batch processing
app/bedrock.py   Bedrock client, prompt, response parsing
tests/           pytest suite (Bedrock mocked): parsing, prompt fencing, routes, batch limits
Dockerfile       python:3.11-slim + gunicorn + health check
```

## Tests

```bash
pytest -q
ruff check app tests
```

CI runs ruff, pytest and a Docker build on every push.

## License

MIT
