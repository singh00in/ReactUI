import os
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import requests
from azure.identity import DefaultAzureCredential
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="DocAnalyzer RedAgent Backend")

_credential: DefaultAzureCredential | None = None

##FastAPI code, acquire bearer tokens via DefaultAzureCredential / ManagedIdentityCredential
##MANAGED_IDENTITY_CLIENT_ID = "0f8659b9-ac9e-4b10-b452-eb22de0db5fa"
def _get_credential() -> DefaultAzureCredential:
    global _credential
    if _credential is None:
        _credential = DefaultAzureCredential()
    return _credential


class ChatRequest(BaseModel):
    message: str


def _resolve_endpoint_url() -> str:
    raw_url = os.getenv("FOUNDRY_RESPONSES_URL", "").strip()
    if not raw_url:
        raise RuntimeError("FOUNDRY_RESPONSES_URL environment variable is not set.")

    api_version = os.getenv("FOUNDRY_API_VERSION", "").strip()
    if not api_version:
        return raw_url

    parts = urlsplit(raw_url)
    query_params = dict(parse_qsl(parts.query, keep_blank_values=True))
    query_params.setdefault("api-version", api_version)
    new_query = urlencode(query_params)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, new_query, parts.fragment))


def _build_payload(user_message: str) -> dict[str, Any]:
    input_format = os.getenv("FOUNDRY_INPUT_FORMAT", "string").strip().lower()
    if input_format == "messages":
        payload: dict[str, Any] = {
            "input": [
                {
                    "role": "user",
                    "content": user_message,
                }
            ]
        }
    else:
        payload = {
            "input": user_message,
        }

    model_name = os.getenv("FOUNDRY_MODEL", "").strip()
    if model_name:
        payload["model"] = model_name

    return payload


def _extract_reply_text(data: Any) -> str:
    if isinstance(data, str):
        return data

    if isinstance(data, dict):
        if data.get("output_text"):
            return str(data["output_text"])

        if data.get("reply"):
            return str(data["reply"])

        output = data.get("output")
        if isinstance(output, list):
            texts: list[str] = []
            for item in output:
                if not isinstance(item, dict):
                    continue
                if item.get("text"):
                    texts.append(str(item["text"]))
                content = item.get("content")
                if isinstance(content, list):
                    for part in content:
                        if isinstance(part, dict) and part.get("text"):
                            texts.append(str(part["text"]))
            if texts:
                return "\n".join(texts)

    return str(data)

## this token scope is defind to the ai.azure.com  for direct calling the Agent end point
def call_foundry_agent(user_message: str) -> str:
    endpoint_url = _resolve_endpoint_url()
    ##token = _get_credential().get_token("https://ai.azure.com/.default").token ## being used for direct agent call 
    token = _get_credential().get_token("api://522a0de2-e5b8-450f-a253-1282ce28b062/.default").token
    ## above scope is Application (Client) ID of the Entra ID app registration configured as your APIM audience.

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    payload = _build_payload(user_message)

    response = requests.post(
        endpoint_url,
        headers=headers,
        json=payload,
        timeout=60,
    )
    if not response.ok:
        raise RuntimeError(
            f"Foundry HTTP {response.status_code} for {endpoint_url}: {response.text}"
        )

    return _extract_reply_text(response.json())


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/api/chat")
def chat_endpoint(payload: ChatRequest):
    cleaned_message = payload.message.strip()
    if not cleaned_message:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    try:
        reply_text = call_foundry_agent(cleaned_message)
        return {"reply": reply_text}
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", flush=True)
        raise HTTPException(status_code=500, detail=f"Agent error: {exc}") from exc