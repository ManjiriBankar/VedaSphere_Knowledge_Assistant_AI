"""
Sensitive data scanner for uploaded documents.
Detects API keys, passwords, tokens, secrets, and other credentials
before they get indexed into the vector store.
"""
import re
from typing import List, Dict, Any
from pathlib import Path


# ── Pattern definitions ────────────────────────────────────────────────────────

PATTERNS: List[Dict[str, Any]] = [
    # OpenAI
    {"type": "OpenAI API Key",        "regex": r"sk-[A-Za-z0-9]{20,}"},
    # Google / GCP
    {"type": "Google API Key",        "regex": r"AIza[0-9A-Za-z\-_]{35}"},
    {"type": "GCP Service Account",   "regex": r'"private_key":\s*"-----BEGIN (RSA )?PRIVATE KEY'},
    # AWS
    {"type": "AWS Access Key ID",     "regex": r"AKIA[0-9A-Z]{16}"},
    {"type": "AWS Secret Key",        "regex": r"(?i)aws.{0,20}secret.{0,20}['\"][0-9a-zA-Z/+]{40}['\"]"},
    # GitHub / GitLab
    {"type": "GitHub Token",          "regex": r"gh[pousr]_[A-Za-z0-9]{36,}"},
    {"type": "GitLab Token",          "regex": r"glpat-[A-Za-z0-9\-_]{20,}"},
    # Generic secrets / passwords
    {"type": "Generic Password",      "regex": r"(?i)(password|passwd|pwd)\s*[=:]\s*['\"]?.{6,}['\"]?"},
    {"type": "Generic Secret",        "regex": r"(?i)(secret|secret_key|app_secret)\s*[=:]\s*['\"]?.{8,}['\"]?"},
    {"type": "Generic Token",         "regex": r"(?i)(token|access_token|auth_token|api_token)\s*[=:]\s*['\"]?[A-Za-z0-9\-_.]{16,}['\"]?"},
    # Private keys
    {"type": "Private Key",           "regex": r"-----BEGIN (RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----"},
    # JWT
    {"type": "JWT Token",             "regex": r"eyJ[A-Za-z0-9\-_]+\.eyJ[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_.+/=]+"},
    # Database connection strings
    {"type": "Database URL",          "regex": r"(?i)(postgres|mysql|mongodb|redis|sqlite):\/\/[^:]+:[^@]+@"},
    # Stripe
    {"type": "Stripe Key",            "regex": r"sk_(live|test)_[A-Za-z0-9]{24,}"},
    # Slack
    {"type": "Slack Token",           "regex": r"xox[baprs]-[A-Za-z0-9\-]{10,}"},
    # Generic high-entropy strings that look like secrets
    {"type": "Possible Secret (high entropy)", "regex": r"(?i)(key|secret|token|password|credential)\s*[=:]\s*['\"]?[A-Za-z0-9+/]{32,}['\"]?"},
]

# Compile all patterns once
_COMPILED = [(p["type"], re.compile(p["regex"])) for p in PATTERNS]


def _mask(value: str) -> str:
    """Show first 4 and last 4 chars, mask the middle."""
    if len(value) <= 8:
        return "*" * len(value)
    return value[:4] + "*" * (len(value) - 8) + value[-4:]


def _mask_line(line: str) -> str:
    """Replace all sensitive matches in a line with masked versions for safe display."""
    masked_line = line
    for _, regex in _COMPILED:
        def replace_with_mask(m):
            return _mask(m.group(0))
        masked_line = regex.sub(replace_with_mask, masked_line)
    return masked_line


def scan_text(text: str) -> List[Dict[str, str]]:
    """
    Scan a block of text for sensitive patterns.
    Returns a list of findings: {type, masked_value, line_preview}.
    line_preview has all secrets masked — safe to send to frontend.
    Deduplicates by (type, masked_value).
    """
    findings = []
    seen = set()
    lines = text.splitlines()

    for line_num, line in enumerate(lines, start=1):
        for pattern_type, regex in _COMPILED:
            for match in regex.finditer(line):
                raw = match.group(0)
                masked = _mask(raw)
                key = (pattern_type, masked)
                if key in seen:
                    continue
                seen.add(key)

                # Mask ALL secrets in the preview line before sending to frontend
                safe_preview = _mask_line(line.strip())
                if len(safe_preview) > 120:
                    safe_preview = safe_preview[:120] + "..."

                findings.append({
                    "type": pattern_type,
                    "masked_value": masked,
                    "line": line_num,
                    "line_preview": safe_preview,
                })

    return findings


def extract_plain_text(filepath: str) -> str:
    """
    Extract plain text from a document for scanning purposes only.
    Handles PDF, DOCX, TXT. Images are skipped (can't scan binary).
    """
    ext = Path(filepath).suffix.lower()

    if ext == ".txt":
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()

    if ext == ".pdf":
        try:
            from pypdf import PdfReader
            reader = PdfReader(filepath)
            parts = []
            for page in reader.pages:
                text = page.extract_text()
                if text:
                    parts.append(text)
            return "\n".join(parts)
        except Exception:
            return ""

    if ext in (".docx", ".doc"):
        try:
            from docx import Document
            doc = Document(filepath)
            return "\n".join([p.text for p in doc.paragraphs])
        except Exception:
            return ""

    return ""  # images and unsupported types — nothing to scan


def redact_text(text: str) -> str:
    """Replace all sensitive matches in text with [REDACTED]."""
    for _, regex in _COMPILED:
        text = regex.sub("[REDACTED]", text)
    return text


def scan_document(filepath: str) -> List[Dict[str, str]]:
    """Scan a document file and return all sensitive findings."""
    text = extract_plain_text(filepath)
    if not text.strip():
        return []
    return scan_text(text)
