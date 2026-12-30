"""Narrow, standalone HTTPS adapter. No provider SDK credentials or arbitrary origins."""

import http.client
import json
import re
import ssl
from collections.abc import Mapping

from dify_plugin.errors.model import (
    CredentialsValidateFailedError,
    InvokeAuthorizationError,
    InvokeBadRequestError,
    InvokeConnectionError,
    InvokeRateLimitError,
    InvokeServerUnavailableError,
)

EMBED = "textmine/document-embed-v1"
RERANK = "textmine/document-rerank-v1"
PATHS = {EMBED: "/v1/embeddings", RERANK: "/v1/rerank"}
REGIONS = {
    "eu": ("eu.documents.textmine.com", "swedencentral", "SE"),
    "us": ("us.documents.textmine.com", "eastus", "US"),
}
LIMIT = 64 * 1024
MAX_RESPONSE = 1024 * 1024


def check_key(credentials):
    if not isinstance(credentials, Mapping):
        raise InvokeAuthorizationError()
    region, key = credentials.get("region"), credentials.get("api_key")
    if (
        not isinstance(region, str)
        or region not in REGIONS
        or not isinstance(key, str)
        or not re.fullmatch(r"tdai_" + region + r"_[A-Za-z0-9_-]{43}", key)
    ):
        raise InvokeAuthorizationError("Use a standalone key from the selected region.")
    return region, key


def valid_text(value):
    if not isinstance(value, str) or not value.strip() or "\0" in value or len(value) > LIMIT:
        raise InvokeBadRequestError("Each input must be a nonempty passage within the API limits.")
    try:
        value.encode("utf-8")
    except UnicodeError:
        raise InvokeBadRequestError("Invalid Unicode text.") from None
    return value


def invalid():
    raise InvokeServerUnavailableError("Invalid TextMine result. Check usage before retrying.")


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            invalid()
        result[key] = value
    return result


def request(credentials, model=None, data=None):
    region, key = check_key(credentials)
    if model is None and data is None:
        path, raw = "/v1/models", None
    elif isinstance(model, str) and model in PATHS and isinstance(data, dict):
        path = PATHS[model]
        raw = json.dumps(
            {**data, "model": model}, ensure_ascii=False, allow_nan=False, separators=(",", ":")
        ).encode()
        if len(raw) > LIMIT:
            raise InvokeBadRequestError("Split the input into smaller requests under 64 KiB.")
    else:
        raise InvokeBadRequestError("Unsupported TextMine operation.")

    # One request only. A redirect, timeout or failed validation must never replay paid work.
    conn = http.client.HTTPSConnection(
        REGIONS[region][0], timeout=95, context=ssl.create_default_context()
    )
    try:
        conn.request(
            "GET" if raw is None else "POST",
            path,
            body=raw,
            headers={
                "Authorization": "Bearer " + key,
                "Content-Type": "application/json",
                "Accept": "application/json",
                "Accept-Encoding": "identity",
                "Connection": "close",
            },
        )
        res = conn.getresponse()
        if res.status in (401, 403):
            raise InvokeAuthorizationError()
        if res.status == 402:
            raise InvokeBadRequestError(
                "Document AI usage is unavailable. Check the account limit."
            )
        if res.status == 429:
            raise InvokeRateLimitError("The regional worker is busy.")
        if res.status in (400, 413, 415, 422):
            raise InvokeBadRequestError("Check the query, passage lengths and batch size.")
        if res.status != 200:
            raise InvokeServerUnavailableError(
                "Check regional availability and usage before retrying."
            )
        if (
            res.getheader("Content-Type", "").lower().split(";")[0].strip() != "application/json"
            or res.getheader("Content-Encoding", "identity") != "identity"
        ):
            invalid()
        body = res.read(MAX_RESPONSE + 1)
        if len(body) > MAX_RESPONSE:
            invalid()
        result = json.loads(
            body.decode("utf-8"), object_pairs_hook=_object, parse_constant=lambda _: invalid()
        )
        if not isinstance(result, dict) or (model and result.get("model") != model):
            invalid()
        return result
    except (OSError, http.client.HTTPException):
        raise InvokeConnectionError(
            "Could not verify the result. Check usage before retrying."
        ) from None
    except (ValueError, TypeError, RecursionError):
        raise InvokeServerUnavailableError("Malformed Document AI response.") from None
    finally:
        conn.close()


def validate(credentials, model=None):
    """GET only. Never consume a search or send invented input while saving a credential."""
    try:
        region, _ = check_key(credentials)
        _, location, country = REGIONS[region]
        entries = request(credentials).get("data")
        if not isinstance(entries, list):
            invalid()
        allowed = set()
        for entry in entries:
            if (
                not isinstance(entry, dict)
                or entry.get("deployment_region") != region.upper()
                or (entry.get("datacenters") != [{"country_code": country, "region": location}])
            ):
                invalid()
            key = entry.get("id")
            if key not in PATHS or entry.get("available", True) is not True:
                continue
            if key in allowed or entry.get("path") != PATHS[key]:
                invalid()
            if key == EMBED and entry.get("dimensions") != 768:
                invalid()
            allowed.add(key)
        if not allowed or (model is not None and model not in allowed):
            invalid()
    except Exception:
        raise CredentialsValidateFailedError(
            "Check the Document AI region, API key, permitted models and service availability."
        ) from None


class ModelAccess:
    def validate_credentials(self, model, credentials):
        validate(credentials, model)

    @property
    def _invoke_error_mapping(self):
        return {
            cls: [cls]
            for cls in (
                InvokeAuthorizationError,
                InvokeBadRequestError,
                InvokeConnectionError,
                InvokeRateLimitError,
                InvokeServerUnavailableError,
            )
        }
