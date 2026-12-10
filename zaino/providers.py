"""Model calls for Zaino AI.

Order of providers:
1. Ollama on this computer (no key, no limit, no cost).
2. Ollama Cloud (needs a key in config.json or ZAINO_CLOUD_KEY).
3. Google Gemini (needs GEMINI_API_KEY).

Every provider is optional. The app runs if at least one of them answers.
"""

import base64
import io

import requests

TIMEOUT = 180


def _ollama_payload(model, messages, images=None):
    payload_messages = []
    for message in messages:
        payload_messages.append(
            {"role": message["role"], "content": message.get("content", "")}
        )
    if images:
        for message in reversed(payload_messages):
            if message["role"] == "user":
                message["images"] = images
                break
    return {"model": model, "messages": payload_messages, "stream": False}


def _ask_ollama(base_url, model, messages, images, api_key=None, timeout=TIMEOUT):
    url = f"{base_url.rstrip('/')}/api/chat"
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    response = requests.post(
        url,
        headers=headers,
        json=_ollama_payload(model, messages, images),
        timeout=timeout,
    )
    if response.status_code != 200:
        raise RuntimeError(f"HTTP {response.status_code}: {response.text[:160]}")

    data = response.json()
    answer = (data.get("message") or {}).get("content", "").strip()
    if not answer:
        raise RuntimeError("empty answer")
    return answer


def _ask_gemini(model_name, messages, images, api_key):
    try:
        import google.generativeai as genai
    except Exception as error:
        raise RuntimeError("google-generativeai is not installed") from error

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(model_name)

    lines = []
    for message in messages:
        who = "User" if message["role"] == "user" else "Assistant"
        lines.append(f"{who}: {message.get('content', '')}")
    prompt = "\n".join(lines)

    parts = [prompt]
    if images:
        from PIL import Image

        for encoded in images:
            parts.append(Image.open(io.BytesIO(base64.b64decode(encoded))))

    response = model.generate_content(parts)
    answer = (getattr(response, "text", "") or "").strip()
    if not answer:
        raise RuntimeError("empty answer")
    return answer


def list_local_models(base_url, timeout=2):
    """Names of the models that Ollama on this computer already has."""
    try:
        response = requests.get(f"{base_url.rstrip('/')}/api/tags", timeout=timeout)
        if response.status_code != 200:
            return []
        data = response.json()
        return [model.get("name", "") for model in data.get("models", []) if model.get("name")]
    except Exception:
        return []


def generate(messages, images=None, config=None, status=None):
    """Return (answer, provider label). Uses the first provider that answers."""
    config = config or {}
    local = config.get("local", {})
    cloud = config.get("cloud", {})
    gemini = config.get("gemini", {})
    assistant = config.get("assistant", {})

    attempts = {}

    if local.get("enabled", True):
        model = local.get("vision_model") if images else local.get("model")
        attempts["local"] = (
            "Local Ollama",
            lambda m=model: _ask_ollama(
                local.get("base_url", "http://localhost:11434"),
                m,
                messages,
                images,
                timeout=10 if images is None else TIMEOUT,
            ),
        )

    if cloud.get("enabled", True) and cloud.get("api_key"):
        attempts["cloud"] = (
            "Ollama Cloud",
            lambda: _ask_ollama(
                cloud.get("base_url", "https://ollama.com"),
                cloud.get("model", "gpt-oss:120b"),
                messages,
                images,
                api_key=cloud["api_key"],
            ),
        )

    if gemini.get("enabled", True) and gemini.get("api_key"):
        attempts["gemini"] = (
            "Gemini",
            lambda: _ask_gemini(
                gemini.get("model", "gemini-2.0-flash"),
                messages,
                images,
                gemini["api_key"],
            ),
        )

    if not attempts:
        return (
            "",
            "No provider. Start Ollama, or add a key in Settings.",
        )

    preferred = assistant.get("preferred", "local")
    order = list(attempts.keys())
    if preferred in attempts:
        order.remove(preferred)
        order.insert(0, preferred)

    last_error = ""
    for key in order:
        label, call = attempts[key]
        try:
            if status:
                status(label)
            answer = call()
            if answer:
                return answer, label
        except Exception as error:  # a dead provider must not stop the chain
            last_error = str(error)
            continue

    return "", f"All providers failed. Last error: {last_error[:180]}"
