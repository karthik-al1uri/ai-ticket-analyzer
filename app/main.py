from flask import Flask, request, jsonify

app = Flask(__name__)

@app.route("/analyze-ticket", methods=["POST"])
def analyze_ticket():
    data = request.json
    return jsonify(message="Ticket analysis endpoint placeholder")

@app.route("/health", methods=["GET"])
def health():
    return jsonify(status="ok")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
