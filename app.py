from flask import Flask, render_template, request, jsonify, session
import json, requests, os

app = Flask(__name__)
app.secret_key = "secret123"

MEMORY_FILE = "memory.json"
USERS_FILE = "users.json"
CONFIG_FILE = "config.json"

def load_json(file, default):
    if not os.path.exists(file):
        return default
    try:
        with open(file) as f:
            return json.load(f)
    except:
        return default

def save_json(file, data):
    with open(file, "w") as f:
        json.dump(data, f, indent=2)

def score_response(text):
    score = 0
    if len(text) > 50: score += 1
    if "?" in text: score += 1
    if any(w in text.lower() for w in ["because","لأن","يعني"]): score += 1
    return score

def call_ai(messages, config):
    API_KEY = "PUT_YOUR_GROQ_KEY_HERE"
    url = "https://api.groq.com/openai/v1/chat/completions"

    headers = {
        "Authorization": f"Bearer {API_KEY},
        "Content-Type": "application/json"
    }

    data = {
        "model": config["ai"]["model"],
        "messages": messages,
        "temperature": config["ai"]["temperature"]
    }

    try:
        res = requests.post(url, headers=headers, json=data)
        r = res.json()
        if "choices" in r:
            return r["choices"][0]["message"]["content"]
        return "AI Error"
    except Exception as e:
        return str(e)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/login", methods=["POST"])
def login():
    username = request.json.get("username")
    users = load_json(USERS_FILE, {"users": {}})

    if username not in users["users"]:
        users["users"][username] = {"memory": []}

    save_json(USERS_FILE, users)
    session["user"] = username
    return jsonify({"status": "ok"})

@app.route("/chat", methods=["POST"])
def chat():
    user = session.get("user", "guest")
    msg = request.json.get("message")

    users = load_json(USERS_FILE, {"users": {}})
    config = load_json(CONFIG_FILE, {"ai":{"model":"llama3-70b-8192","temperature":0.7}})

    if user not in users["users"]:
        users["users"][user] = {"memory":[]}

    users["users"][user]["memory"].append(msg)
    history = users["users"][user]["memory"][-5:]
    save_json(USERS_FILE, users)

    messages = [{"role":"system","content":"Be smart AI"}]
    for h in history:
        messages.append({"role":"user","content":h})

    reply = call_ai(messages, config)
    score = score_response(reply)

    return jsonify({"response": reply, "score": score})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=81)
