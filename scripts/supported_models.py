"""Write voice-api/supported-models.mdx from a catalogue dump.

The dump is the white-labelled catalogue as customers see it:
{"fetched_at", "providers": {"providers": [...]}, "models": {"stt"|"llm"|"tts": {"models": [...]}}}
Usage: python3 scripts/supported_models.py catalog.json > voice-api/supported-models.mdx
"""
import json
import sys
from datetime import datetime

d = json.load(open(sys.argv[1]))
providers = d["providers"]
if isinstance(providers, dict):
    providers = providers.get("providers") or providers.get("data")
labels = {p["id"]: p["label"] for p in providers}
labels.update({
    "deepseek-ai": "DeepSeek", "moonshotai": "Moonshot AI", "zai": "Z.ai",
    "fishaudio": "Fish Audio", "meta": "Meta", "xai": "xAI", "google": "Google",
})
SKIP = {"auto"}
KINDS = [
    ("stt", "Speech-to-text", "`stt`"),
    ("llm", "Language models", "`llm`"),
    ("tts", "Text-to-speech", "`tts`"),
]
day = datetime.fromisoformat(d["fetched_at"].replace("Z", "+00:00")).strftime("%-d %B %Y")


def vendor(mid):
    return mid.split("/", 1)[0]


def models(kind):
    rows = [m for m in d["models"][kind]["models"] if m["id"] not in SKIP]
    by = {}
    for m in rows:
        by.setdefault(vendor(m["id"]), []).append(m)
    order = sorted(by, key=lambda v: labels.get(v, v).lower())
    return rows, [(v, by[v]) for v in order]


def langs(m):
    n = len(m.get("languages") or [])
    if not n:
        return "–"
    s = f"{n}"
    if m.get("multilingual"):
        s += ", auto-detect (`multi`)"
    return s


def status(m):
    if m["status"] == "active":
        return ""
    note = m.get("status_note") or ""
    if note.startswith("retires "):
        when, _, use = note[len("retires "):].partition("; use ")
        return f"Deprecated: retires {when}. Use `{use}`" if use else f"Deprecated: retires {when}"
    return m["status"].capitalize() + (f": {note}" if note else "")


out = []
w = out.append
counts = {k: len(models(k)[0]) for k, _, _ in KINDS}
w('---')
w('title: "Supported models"')
w('description: "Every speech-to-text, language and text-to-speech model a Voice API agent can use, by provider."')
w('---')
w('')
w(f"These are the models in the catalogue on {day}: {counts['stt']} speech-to-text, "
  f"{counts['llm']} language and {counts['tts']} text-to-speech models. They all run on Omnia "
  "and are billed from your credits, so you need no account or key with the provider.")
w('')
w("Put the **Model id** in the agent definition's `models`, with `provider` set to `\"omnia\"`:")
w('')
w('```json')
w('{ "provider": "omnia", "model": "deepgram/nova-3", "language": "en" }')
w('```')
w('')
w("New models are added and old ones retired regularly. The live list is always")
w("`GET /api/v2/catalog/providers/omnia/models?kind=stt|llm|tts`: see")
w("[Models and voices](/voice-api/models-and-voices) for how to check a model's languages,")
w("options and voices.")
w('')
w('| Provider | Speech-to-text | Language models | Text-to-speech |')
w('| --- | --- | --- | --- |')
allv = {}
for k, _, _ in KINDS:
    for v, ms in models(k)[1]:
        allv.setdefault(v, {})[k] = len(ms)
for v in sorted(allv, key=lambda v: labels.get(v, v).lower()):
    c = allv[v]
    w(f"| {labels.get(v, v)} | {c.get('stt', '–')} | {c.get('llm', '–')} | {c.get('tts', '–')} |")
w('')

for k, title, slot in KINDS:
    rows, groups = models(k)
    w(f"## {title}")
    w('')
    if k == "stt":
        w("Used in the `stt` slot. **Languages** is how many language codes the model lists. "
          "Models marked `multi` can detect the caller's language themselves: set `\"language\": \"multi\"`.")
    elif k == "llm":
        w("Used in the `llm` slot. Language models take no `language`: they follow the language of "
          "your instructions and the caller.")
    else:
        w("Used in the `tts` slot, together with a `voice` that the model supports. "
          "Find voices for a language in the [voice directory](/voice-api/models-and-voices#the-voice-directory).")
    w('')
    for v, ms in groups:
        w(f"### {labels.get(v, v)}")
        w('')
        if k == "llm":
            w('| Model id | Name | Notes |')
            w('| --- | --- | --- |')
            for m in ms:
                w(f"| `{m['id']}` | {m.get('name') or '–'} | {status(m)} |")
        else:
            w('| Model id | Name | Languages | Notes |')
            w('| --- | --- | --- | --- |')
            for m in ms:
                w(f"| `{m['id']}` | {m.get('name') or '–'} | {langs(m)} | {status(m)} |")
        w('')

w("## Deprecated models")
w('')
w("A deprecated model still works until its retirement date; after that, calls with it fail and "
  "validation flags it. The **Notes** column names the replacement. "
  "[`POST /api/v2/agents/validate`](/voice-api/agents) warns about deprecated models in your agents "
  "before the date.")
w('')
w("## Your own provider account")
w('')
w("The models above run on Omnia with no setup. The catalogue also lists providers you can use "
  "with **your own account** at that provider. Their entries in "
  "`GET /api/v2/catalog/providers` say `platform_configured: false`, list the `credential_fields` "
  "they need, and the agent's model spec then needs `credentials`. In the dashboard, switch "
  "a model to **Your own account** in the agent builder and paste the key once: it is saved as a "
  "workspace secret, and the agent stores only its reference.")
w('')
w("The provider bills you for that model, and the minute costs less: the standard 8 credits, "
  "minus 1 for your own speech-to-text, 2 for your own language model and 2 for your own "
  "text-to-speech, so 3 credits a minute with all three on your own accounts. A model counts as "
  "yours for a call only when it actually ran on your account: if a backup model on Omnia takes "
  "over, that part of the call pays the standard rate.")
w('')
own = [p for p in providers if not p.get("platform_configured")]
for k, title, _ in KINDS:
    names = sorted((p["label"] for p in own if k in p["kinds"]), key=str.lower)
    w(f"- **{title}** ({len(names)}): " + ", ".join(names))
w('')
w("If you just want a model to work, use `omnia`.")
print("\n".join(out))
