# DFD Parser & Draw.io XML Generator

A Python tool to automatically generate **Data Flow Diagrams (DFDs)** from a structured system description using Google Gemini (Generative AI) and produce **draw.io XML** for visualization.

---

## Features

- Converts structured system input into **DFD JSON**.
- Automatically extracts:
  - **External Entities** (users, third-party services)
  - **Processes** (key features, access methods, cyber controls)
  - **Data Stores** (databases, tables, datastores)
  - **Data Flows** (Source → Process → Target)
  - **Deployment environment** (from hosting info)
  - **PII data** (from sensitive data)
- Generates **numbered data flows**.
- Produces **draw.io compatible XML** for easy diagram creation.
- Handles unique, validated DFD elements with proper title casing.

---

## Input Schema

Input JSON (`structured_input`) should follow this structure:

```json
{
  "structured_input": {
    "users": ["array of user types"],
    "systempurpose": "overall purpose of the system",
    "keyfeatures": "comma-separated list of system features",
    "hostingenvironment": "deployment environment",
    "sensitivedata": "comma-separated list of sensitive data types",
    "thirdpartyservices": ["array of external services"],
    "accessmethods": ["array of system access methods"],
    "cybercontrols": ["array of cyber controls"]
  }
}
```
---

Expected output:

```json
{
  "DFD features": {
    "external_entities": ["Properly capitalized entity names"],
    "processes": ["Properly capitalized process names"],
    "data_stores": ["Properly named databases/storage locations"],
    "data_flows": ["1. Source → Process → Target"],
    "deployment": "Environment description",
    "piidata": ["Capitalized sensitive data items"]
  }
}
```
---

## How to run

Run parser.py using the following command

```bash

python parser.py input.json output
```

---

input.json is the input file. Rename if required but make sure Input file is .json only.

output can be named to anything the user wishes, it will generate the output files using that name.


