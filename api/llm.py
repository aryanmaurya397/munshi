"""Free language models, used for words only. Every failure falls back to rules and templates."""
import functools, json, os, re, urllib.request

# Named versions, tried in order: the "latest" alias was overloaded when we tested it.
GEMINI = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite,gemini-3.1-flash-lite").split(",")
GROQ = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
NUMBER_WORDS = re.compile(r"\b(?:two|three|four|five|six|seven|eight|nine|ten|dozens?|hundreds?|thousands?|lakhs?|crores?|millions?|"
                          r"half|twice|double[sd]?|triple[sd]?|quarter|percent|majority)\b|%|₹", re.I)
SLOT = re.compile(r"\{([a-z0-9_.]+)\}")


def _post(url, body, headers, wait=7):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", "User-Agent": "munshi/1", **headers})
    with urllib.request.urlopen(req, timeout=wait) as r:
        return json.load(r)


def _gemini(prompt, key, model=GEMINI[0], wait=7):
    r = _post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
              {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"}},
              {"x-goog-api-key": key}, wait)
    return "".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"] if not p.get("thought"))


def _groq(prompt, key):
    r = _post("https://api.groq.com/openai/v1/chat/completions",
              {"model": GROQ, "temperature": 0.2, "response_format": {"type": "json_object"}, "messages": [{"role": "user", "content": prompt}]},
              {"Authorization": f"Bearer {key}"})
    return r["choices"][0]["message"]["content"]


@functools.lru_cache(256)
def _ask(prompt):
    tries = [(functools.partial(_gemini, model=m), "GEMINI_API_KEY") for m in GEMINI] + [(_groq, "GROQ_API_KEY")]
    for call, name in tries:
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
