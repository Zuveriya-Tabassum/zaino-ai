"""Documents for Zaino AI: resume, job description, notes.

The text of these files goes into the system prompt, so answers can use your
real facts instead of made-up ones.
"""

import os

SUPPORTED = (".txt", ".md", ".markdown", ".csv", ".log", ".pdf")
LIMIT = 9000


def read_file(path):
    ext = os.path.splitext(path)[1].lower()

    if ext == ".pdf":
        try:
            from pypdf import PdfReader
        except Exception:
            return ""
        try:
            reader = PdfReader(path)
            return "\n".join((page.extract_text() or "") for page in reader.pages)
        except Exception:
            return ""

    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as handle:
            return handle.read()
    except OSError:
        return ""


def load_documents(paths, limit=LIMIT):
    parts = []
    for path in paths or []:
        text = read_file(path).strip()
        if not text:
            continue
        parts.append(f"[{os.path.basename(path)}]\n{text}")

    joined = "\n\n".join(parts).strip()
    if len(joined) > limit:
        joined = joined[:limit] + "\n[cut]"
    return joined


def build_system_prompt(base_prompt, documents="", language="English"):
    prompt = base_prompt
    if language:
        prompt += f" Answer in {language}."
    if documents:
        prompt += (
            "\n\nHere are my real documents. Use these facts when they help, "
            "and do not invent facts that are not in them:\n\n" + documents
        )
    return prompt
