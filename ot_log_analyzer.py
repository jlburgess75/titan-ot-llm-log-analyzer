#!/usr/bin/env python3
import json
import sys
import requests

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
MODEL = "mistral"

SYSTEM_PROMPT = """You are an OT/ICS SOC analyst assistant.
Return ONLY valid JSON with these keys:
- summary
- suspicious_indicators
- likely_attack_or_issue
- mitre_attack_mapping
- recommended_actions
- splunk_queries
- confidence_overall
"""

def call_ollama(prompt):
    payload = {
        "model": MODEL,
        "prompt": prompt,
        "system": SYSTEM_PROMPT,
        "stream": False
    }
    r = requests.post(OLLAMA_URL, json=payload)
    r.raise_for_status()
    return r.json()["response"]

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 ot_log_analyzer.py <logfile>")
        sys.exit(1)

    with open(sys.argv[1], "r", encoding="utf-8", errors="ignore") as f:
        log_text = f.read()

    prompt = f"Analyze these OT logs:\n\n{log_text}\n\nReturn structured JSON."

    response = call_ollama(prompt)

    print(response)

if __name__ == "__main__":
    main()
