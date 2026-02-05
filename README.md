# AI Ticket Analyzer (Amazon Bedrock)

A small, realistic GenAI backend project: a Dockerized Flask API + simple web form that takes a support ticket (title + description) and uses **Amazon Bedrock (Anthropic Claude Haiku)** to return a structured triage result:

- **summary**
- **urgency** (Low / Medium / High)
- **recommended_action**

---

## What this project does

1. You submit a support ticket (via the webpage or API).
2. The Flask server calls **Amazon Bedrock** to invoke a Claude model.
3. The model returns a JSON triage analysis.
4. The server returns that JSON to you (and renders it on the webpage when using the form).

---

## Endpoints

- `GET /`  
  Web form demo UI (submit ticket + view results)

- `GET /health`  
  Health check

- `GET /config`  
  Shows active AWS region and model id

- `POST /analyze-ticket`  
  Analyze a ticket (JSON request → JSON response)

---

## Expected Output

Example response from `POST /analyze-ticket`:

```json
{
  "summary": "Visa payments are failing with error code 502 for multiple customers since yesterday.",
  "urgency": "High",
  "recommended_action": "Investigate the payment gateway logs and resolve the 502 errors immediately."
}
