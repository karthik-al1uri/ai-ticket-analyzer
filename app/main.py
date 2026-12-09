import os
from concurrent.futures import ThreadPoolExecutor

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template_string, request

from bedrock import TicketAnalysisError, analyze_ticket

load_dotenv()

MAX_TITLE = 200
MAX_DESCRIPTION = 5000
MAX_BATCH = 20

HTML_PAGE = """
<!doctype html>
<html>
<head>
  <title>AI Ticket Analyzer</title>
  <style>
    body { font-family: Arial, sans-serif; margin: 40px; max-width: 640px; }
    input, textarea { width: 100%; padding: 8px; box-sizing: border-box; }
    textarea { height: 120px; }
    button { padding: 10px 20px; margin-top: 10px; }
    .result { margin-top: 30px; background: #f5f5f5; padding: 20px; }
    .error { color: #b00020; }
    .High { color: #b00020; } .Medium { color: #b26a00; } .Low { color: #2e7d32; }
  </style>
</head>
<body>
  <h1>AI Ticket Analyzer</h1>
  <form method="post">
    <p><label>Title</label><br>
      <input type="text" name="title" maxlength="{{ max_title }}" value="{{ title or '' }}" required></p>
    <p><label>Description</label><br>
      <textarea name="description" maxlength="{{ max_description }}" required>{{ description or '' }}</textarea></p>
    <button type="submit">Analyze Ticket</button>
  </form>
  {% if error %}<p class="error">{{ error }}</p>{% endif %}
  {% if result %}
  <div class="result">
    <h2>AI Analysis</h2>
    <p><strong>Summary:</strong> {{ result.summary }}</p>
    <p><strong>Urgency:</strong> <span class="{{ result.urgency }}">{{ result.urgency }}</span></p>
    <p><strong>Category:</strong> {{ result.category }} &middot; <strong>Sentiment:</strong> {{ result.sentiment }}</p>
    <p><strong>Recommended Action:</strong> {{ result.recommended_action }}</p>
    {% if result.raw_model_output %}<pre>{{ result.raw_model_output }}</pre>{% endif %}
  </div>
  {% endif %}
</body>
</html>
"""


def validate(title, description):
    title = (title or "").strip()
    description = (description or "").strip()
    if not title or not description:
        return title, description, "Title and description are required."
    if len(title) > MAX_TITLE or len(description) > MAX_DESCRIPTION:
        return title, description, "Title or description is too long."
    return title, description, None


def create_app(analyzer=analyze_ticket):
    app = Flask(__name__)

    @app.route("/", methods=["GET", "POST"])
    def home():
        ctx = {"result": None, "error": None, "title": "", "description": "",
               "max_title": MAX_TITLE, "max_description": MAX_DESCRIPTION}
        if request.method == "POST":
            title, description, error = validate(request.form.get("title"), request.form.get("description"))
            ctx.update(title=title, description=description, error=error)
            if not error:
                try:
                    ctx["result"] = analyzer(title, description)
                except TicketAnalysisError:
                    ctx["error"] = "The model could not be reached. Check your AWS credentials and region."
        return render_template_string(HTML_PAGE, **ctx)

    @app.post("/api/analyze")
    @app.post("/analyze-ticket")  # original endpoint name, kept for compatibility
    def api_analyze():
        body = request.get_json(silent=True) or {}
        title, description, error = validate(body.get("title"), body.get("description"))
        if error:
            return jsonify(error=error), 400
        try:
            return jsonify(analyzer(title, description))
        except TicketAnalysisError as exc:
            return jsonify(error="analysis_failed", detail=str(exc)), 502

    @app.post("/api/analyze/batch")
    def api_analyze_batch():
        body = request.get_json(silent=True) or {}
        tickets = body.get("tickets")
        if not isinstance(tickets, list) or not tickets:
            return jsonify(error="Send {\"tickets\": [{\"title\": ..., \"description\": ...}, ...]}"), 400
        if len(tickets) > MAX_BATCH:
            return jsonify(error=f"At most {MAX_BATCH} tickets per batch."), 400

        def one(ticket):
            ticket = ticket if isinstance(ticket, dict) else {}
            title, description, error = validate(ticket.get("title"), ticket.get("description"))
            if error:
                return {"error": error}
            try:
                return analyzer(title, description)
            except TicketAnalysisError:
                return {"error": "analysis_failed"}

        with ThreadPoolExecutor(max_workers=min(8, len(tickets))) as pool:
            results = list(pool.map(one, tickets))
        counts = {level: sum(r.get("urgency") == level for r in results) for level in ("High", "Medium", "Low")}
        return jsonify(results=results, summary={"total": len(results), **counts,
                                                 "failed": sum("error" in r for r in results)})

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.get("/config")
    def config():
        return jsonify(region=os.getenv("AWS_REGION", "us-east-1"), model_id=os.getenv("BEDROCK_MODEL_ID"))

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
