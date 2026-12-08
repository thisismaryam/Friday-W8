"""FRIDAY's hands: the tool cards, the model call and the tool loop, in the OpenAI shape.

Every route on the free options page (/free-options) speaks the OpenAI shape, so this file does too. The lab
lab-s2v2-tool-loop built the same loop in Anthropic's shape; deck s2-w8-d1 note openai-request shows both sides of
this one: the request you send, and the reply you read.

Settings come from environment variables, never from the code (deck s2-w8-d5, predict where-key):
    MODEL_BASE_URL   for example http://localhost:11434/v1 for Ollama, or the base URL on /free-options
    MODEL_API_KEY    your key (any text for Ollama)
    FRIDAY_MODEL     a model on that route that can call tools (the same names as your Week 6 server)
"""
import json
import os
import time
import urllib.error
import urllib.request

from server import accounts, weather

MAX_TURNS = 10   # deck s2-w8-d1, reel round-trip: after ten turns, FRIDAY stops and says so

SYSTEM = ("You are FRIDAY, a helpful assistant. When the user asks you to add, note or remember a task, call add_task. "
          "When they ask about the weather, rain, an umbrella or the temperature somewhere, call get_weather with that "
          "place's latitude and longitude. Answer in one or two short sentences.")

# The tool cards (deck s2-w8-d2, note tool-card): a name, a description that briefs the model, and the inputs as a
# JSON schema. In the OpenAI shape each card is wrapped in {"type": "function", "function": {...}} and the inputs
# are called "parameters".
TOOLS = [
    {"type": "function", "function": {
        "name": "add_task",
        "description": "Adds one task to the signed-in person's to-do list. Use it when they ask you to add, note or "
                       "remember something to do. Don't use it to answer a question. The title is the task in a few words.",
        "parameters": {
            "type": "object",
            "properties": {"title": {"type": "string", "description": "The task, 1 to 100 characters, e.g. buy milk"}},
            "required": ["title"],
        },
    }},
    # TODO 6 (deck s2-w8-d1, note openai-request; deck s2-w8-d2, note tool-card; deck s2-w8-d3, note city-to-numbers):
    #   add the get_weather card, the same shape as add_task above. Its "parameters" need two numbers, "latitude"
    #   and "longitude", both required (in a JSON schema a number is {"type": "number"}). The weather service wants
    #   a point on the map, not a city name, so the description tells the model to work out the place's latitude
    #   and longitude from the city name itself, and when to use the tool (weather, rain, umbrella, temperature).
    {"type": "function", "function": {
        "name": "get_weather",
        "description": "Gets the weather for a place. Use for questions about weather, rain, umbrellas or temperature. "
                       "Work out the place's latitude and longitude from its city name.",
        "parameters": {
            "type": "object",
            "properties": {
                "latitude": {"type": "number"},
                "longitude": {"type": "number"},
            },
            "required": ["latitude", "longitude"],
        },
    }},
]


class ModelUnreachable(Exception):
    """Raised when the model can't be reached or answers with an error. /api/chat turns it into a 503."""


def post_json(url, body, key, timeout=20):
    """The real HTTP call (Week 6, deck s2-w6-d4). The tests replace this with a fake model, so they never use the network."""
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer " + key,
                                          "User-Agent": "friday/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except (urllib.error.URLError, TimeoutError, ValueError) as e:   # HTTPError is a kind of URLError
        raise ModelUnreachable(str(e))


def call_model(messages):
    """One request to the model with the whole conversation so far. Returns the reply as a dict."""
    base = os.environ.get("MODEL_BASE_URL", "").rstrip("/")
    if not base:
        raise ModelUnreachable("MODEL_BASE_URL is not set")
    body = {"model": os.environ.get("FRIDAY_MODEL", ""), "messages": messages}
    # TODO 7 (deck s2-w8-d1, note openai-request): the model can only ask for tools it was shown. Send the cards with
    #   every request: put TOOLS in body["tools"], and "auto" in body["tool_choice"] (the model decides).
    body["tools"] = TOOLS
    body["tool_choice"] = "auto"
    return post_json(base + "/chat/completions", body, os.environ.get("MODEL_API_KEY", ""))


def add_task_tool(user_id, args):
    """add_task: checks its input in code (deck s2-w8-d2), then writes to this person's tasks only."""
    title = args.get("title")
    if not isinstance(title, str) or not 1 <= len(title.strip()) <= 100:
        return {"ok": False, "error": "title must be text of 1 to 100 characters"}
    db = accounts.open_db()   # this tool's own connection, closed below (Week 7: one per piece of work)
    try:
        task = accounts.add_task(db, user_id, title.strip())
    finally:
        db.close()
    return {"ok": True, "task": task}


def get_weather_tool(user_id, args):
    """get_weather: checks the numbers, then asks the weather service (or the cache)."""
    lat, lon = args.get("latitude"), args.get("longitude")
    for v, top in ((lat, 90), (lon, 180)):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not -top <= v <= top:
            return {"ok": False, "error": "latitude must be a number from -90 to 90, and longitude from -180 to 180"}
    return weather.get_weather(lat, lon, weather.fetch, time.time, weather.CACHE)


TOOL_FUNCTIONS = {"add_task": add_task_tool, "get_weather": get_weather_tool}


def run_tool(call, user_id):
    """Runs one tool call from the model's reply. Returns (the tool message to send back, ok).

    call looks like {"id": "call_7", "type": "function", "function": {"name": "get_weather", "arguments": "{...}"}}.
    """
    # TODO 9 (deck s2-w8-d1, note two-shapes and note openai-request; reel errors): turn the call into ONE message
    #   {"role": "tool", "tool_call_id": call["id"], "content": text} and say whether it worked.
    #   - The inputs arrive as TEXT: args = json.loads(call["function"]["arguments"]). Text that isn't JSON (a
    #     ValueError), or JSON that isn't a dict, is a bad call: answer it with an error, never crash.
    #   - A name that isn't in TOOL_FUNCTIONS: an error result that names the tool.
    #   - Run it: out = TOOL_FUNCTIONS[name](user_id, args). A tool that raises: an error result with the error text.
    #   - out is a dict: content = json.dumps(out), and it worked when out.get("ok") is not False.
    #   Errors are answers too: the content says "error: ..." so the model can retry, switch, or tell the person.
    tool_id = call.get("id")
    function = call.get("function")

    def error_result(reason):
        return {"role": "tool", "tool_call_id": tool_id, "content": f"error: {reason}"}, False

    if not isinstance(function, dict):
        return error_result("missing function")
    name = function.get("name")
    if not isinstance(name, str) or name not in TOOL_FUNCTIONS:
        return error_result(f"unknown tool {name!r}")
    try:
        args = json.loads(function.get("arguments", ""))
    except (TypeError, ValueError) as exc:
        return error_result(str(exc) or "arguments are not valid JSON")
    if not isinstance(args, dict):
        return error_result("arguments must be a JSON object")
    try:
        out = TOOL_FUNCTIONS[name](user_id, args)
    except Exception as exc:
        return error_result(str(exc) or type(exc).__name__)

    content = json.dumps(out)
    message = {"role": "tool", "tool_call_id": tool_id, "content": content}
    return message, out.get("ok") is not False


def chat_with_tools(message, user_id):
    """The tool loop. Returns (reply_text, tools_called), where tools_called lists {"name", "ok"} in order."""
    # TODO 8 (deck s2-w8-d1, lab loop-lab, note openai-request; spot lost-ask): start messages with
    #   {"role": "system", "content": SYSTEM} and {"role": "user", "content": message}, then repeat at most MAX_TURNS
    #   times:
    #   - reply = call_model(messages); msg = reply["choices"][0]["message"]
    #   - append msg itself to messages, tool_calls included (the spot card lost-ask is what happens if you don't)
    #   - no msg.get("tool_calls")? Then msg["content"] is the answer: return it with tools_called.
    #   - otherwise, for each call in msg["tool_calls"]: run_tool(call, user_id), append the tool message, and add
    #     {"name": call["function"]["name"], "ok": ok} to tools_called.
    #   After MAX_TURNS, return a reply that says FRIDAY stopped after 10 turns, with tools_called.
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": message}]
    tools_called = []
    for _ in range(MAX_TURNS):
        reply = call_model(messages)
        msg = reply["choices"][0]["message"]
        messages.append(msg)
        if not msg.get("tool_calls"):
            return msg["content"], tools_called
        for call in msg["tool_calls"]:
            tool_message, ok = run_tool(call, user_id)
            messages.append(tool_message)
            tools_called.append({"name": call["function"]["name"], "ok": ok})
    return f"FRIDAY stopped after {MAX_TURNS} turns.", tools_called
