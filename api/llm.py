"""Free language models, used for words only. Every failure falls back to rules and templates."""
import functools, json, os, re, urllib.request

GEMINI = os.environ.get("GEMINI_MODEL", "gemini-flash-lite-latest")
GROQ = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
NUMBER_WORDS = re.compile(r"\b(?:two|three|four|five|six|seven|eight|nine|ten|dozens?|hundreds?|thousands?|lakhs?|crores?|millions?|"
                          r"half|twice|double[sd]?|triple[sd]?|quarter|percent|majority)\b|%|₹", re.I)
SLOT = re.compile(r"\{([a-z0-9_.]+)\}")


def _post(url, body, headers):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", "User-Agent": "munshi/1", **headers})
    with urllib.request.urlopen(req, timeout=8) as r:
        return json.load(r)


def _gemini(prompt, key):
    r = _post(f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI}:generateContent",
              {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"}},
              {"x-goog-api-key": key})
    return r["candidates"][0]["content"]["parts"][0]["text"]


def _groq(prompt, key):
    r = _post("https://api.groq.com/openai/v1/chat/completions",
              {"model": GROQ, "temperature": 0.2, "response_format": {"type": "json_object"}, "messages": [{"role": "user", "content": prompt}]},
              {"Authorization": f"Bearer {key}"})
    return r["choices"][0]["message"]["content"]


@functools.lru_cache(256)
def _ask(prompt):
    for call, name in ((_gemini, "GEMINI_API_KEY"), (_groq, "GROQ_API_KEY")):
        if key := os.environ.get(name):
            try:
                out = json.loads(call(prompt, key))
                if isinstance(out, dict):
                    return out
            except Exception as e:          # quota, timeout, bad JSON: try the next one
                print("llm", name, type(e).__name__)
    raise LookupError("no language model answered")


def ask(prompt):
    """A JSON object, or None. Failures are not cached, so a later request can succeed."""
    try:
        return _ask(prompt)
    except LookupError:
        return None


def fill(text, facts, limit=420):
    """The number guard: only {slots} we know, and no digits or amounts of the model's own."""
    if not isinstance(text, str) or not text.strip() or len(text) > limit:
        return None
    bare = SLOT.sub("", text)
    if re.search(r"\d", bare) or NUMBER_WORDS.search(bare) or "{" in bare or "}" in bare:
        return None
    if any(s not in facts for s in SLOT.findall(text)):
        return None
    return SLOT.sub(lambda m: facts[m.group(1)], text.strip())
