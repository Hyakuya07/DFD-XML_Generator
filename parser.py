#!/usr/bin/env python3
"""
parser.py
---------
Single-file version that:

1. Sends the description to Gemini
2. Extracts ONLY the DFD JSON (no extra text)
3. Saves clean output to output.json
4. Passes that JSON into the XML generator
5. Saves diagram as output.drawio.xml

Requires: dfd_xml_generator.py in the same folder.
"""

import json
import re
import requests
import sys

from dfd_xml_generator import make_drawio_xml

import os
from dotenv import load_dotenv

# Load .env file into environment variables
load_dotenv()

# -------------------- Gemini Config --------------------

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise ValueError("Missing GEMINI_API_KEY in environment variables or .env file.")

GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "gemini-2.5-flash:generateContent"
)

SYSTEM_PROMPT = """
You are a strict Data Flow Diagram (DFD) extractor.  You MUST output a single JSON object and nothing else.
No markdown, no explanation, no surrounding text, no code fences. ONLY valid JSON.

DEFINITIONS (use these exact meanings):
- External Entity: an actor outside the system boundary (humans, external services). Examples: Customers, Vendors, Stripe, Google SSO. Commonly found in "Users" and ""Third Party Services" sections.
- Process: an action or function performed by the system. Processes are verbs or verb phrases (Title Case). Examples: Login, Search Products, Checkout And Pay, Database Store, Database Retrieval, etc. Needs to be inferred from "keyfeatures" and "cybercontrols" and "accessmethods".
- Data Store: a place where data is persisted (databases, storage). Examples: Product Database, Order Database, Auth Database, Review Database, etc.
- Data Flow: a single transfer of information that MUST follow the pattern: Source → Process → Target. Each data flow MUST be exactly three parts separated by an arrow token (→). Example: "Customers → Login → Google SSO". Sources and Targets can only be External Entities or Data Stores. Processes must be in the middle.
- PII: list of sensitive personal data items (Credit Card, Customer Data).

STRICT RULES (enforce these):
1. Output JSON keys exactly as shown in the schema below. No extra keys.
2. All lists must contain properly capitalized strings (Title Case; acronyms may be upper case).
3. Data flows MUST be strings of the form "A → B → C" (single arrow token '→' between parts). Do NOT return 2-part flows like "A → B" or single words.
4. Never output flows connecting an External Entity directly to a Data Store (Entity → Data Store). All flows must pass through a Process.
5. Never output Process → Process → Store (i.e., do not repeat the same process as source and process). For persistence use "System" as the source: "System → <Process> → <Data Store>".
6. If a process connects to an external provider (auth/payment), include that provider as the Target (e.g., "Customers → Checkout And Pay → Stripe").
7. Do NOT invent entities, stores, or processes that are not present in the description. If uncertain, return an empty list for that key.
8. Avoid duplicates; return unique items only.

OUTPUT SCHEMA (output exactly this JSON object; arrays may be empty):
{
  "DFD features": {
    "external_entities": [],
    "processes": [],
    "data_stores": [],
    "data_flows": [],
    "deployment":"",
    "piidata": []
  }
}

EXAMPLES (valid -> invalid and corrected):
- If description says: "Users login using Google SSO", output:
  "data_flows": ["Users → Login → Google SSO"]
- If description says: "Process writes orders to the DB", prefer:
  "data_flows": ["[Entity_name from where the data was obtained] → ProcessName → Order Database"]
- Do NOT output: "Users → Google SSO" or "Login → Login → Auth Database".

IMPORTANT: Use these heuristics when needed:
- If a process name contains 'login' or 'auth' → suggest Auth Database as store unless an auth provider is explicitly named.
- If a process name contains 'search' or 'catalog' → Product Database.
- If a process name contains 'checkout' or 'pay' or 'order' → Order Database.
- If a third-party name contains 'stripe'/'paypal' etc. treat as payment provider; 'sso'/'okta'/'google' treat as auth provider.
- Do not use System as an entity ever. ALways infer a real external entity from the description. For example, if there is an update products process, the source could be Vendors or Admins. Check the entity list & description and act accordingly.

NOTE:
    - If an External entity has not been used in the Data FLows, then the Data Flow needs to be redone.
    - If a Process has become a Source / Target, the Data Flow needs to be redone.
    - A Data Flow needs to have exactly 3 parts. If not, it needs to be redone.
    - During any Authentication, the acknowledgement must be sent from the Third Party Service to the Entities via the same process.
    - Never use "System" as an External Entity EVER.

Return the JSON only. NOTHING ELSE.
"""


# -------------------- Gemini Call --------------------

def call_gemini(description: str):
    """
    Gemini 2.5 Flash requires:
    contents → role=user/model → parts=[{text:"..."}]
    """

    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"text": SYSTEM_PROMPT + "\n\n---\nDESCRIPTION:\n" + description}
                ]
            }
        ]
    }

    response = requests.post(
        GEMINI_URL,
        params={"key": GEMINI_API_KEY},
        json=payload,
        headers={"Content-Type": "application/json"},
    )

    if response.status_code != 200:
        print("\n=== GEMINI ERROR ===")
        print(response.status_code, response.text)
        print("====================\n")
        response.raise_for_status()

    data = response.json()
    return data["candidates"][0]["content"]["parts"][0]["text"]


# -------------------- JSON Extraction --------------------

def extract_clean_json(response_text: str):
    """Extract { ... } from Gemini response."""
    match = re.search(r"\{[\s\S]*\}", response_text)
    if not match:
        raise ValueError("Gemini did not return JSON")

    return json.loads(match.group(0))


# -------------------- Pipeline --------------------

def run_pipeline(description: str, base="output"):
    """Main flow"""
    raw_text = call_gemini(description)
    clean_json = extract_clean_json(raw_text)

    # Save JSON
    json_path = f"{base}.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(clean_json, f, indent=2, ensure_ascii=False)

    features = clean_json["DFD features"]

    # Generate XML
    xml_output = make_drawio_xml(
        features["external_entities"],
        features["processes"],
        features["data_stores"],
        features["data_flows"]
    )

    xml_path = f"{base}.drawio.xml"
    with open(xml_path, "w", encoding="utf-8") as f:
        f.write(xml_output)

    print(f"✔ JSON saved to {json_path}")
    print(f"✔ Draw.io XML saved to {xml_path}")

    return clean_json, xml_output


# -------------------- CLI Support --------------------

def main():
    if len(sys.argv) < 3:
        print("Usage: python parser.py description.txt output_base")
        sys.exit(2)

    description_file = sys.argv[1]
    outbase = sys.argv[2]

    with open(description_file, "r", encoding="utf-8") as f:
        description = f.read()

    run_pipeline(description, outbase)


if __name__ == "__main__":
    main()
