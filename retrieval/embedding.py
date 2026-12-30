"""Symmetric v5 indexing and query vectors, in original input order."""

import math
from decimal import Decimal
from time import monotonic

from dify_plugin import TextEmbeddingModel
from dify_plugin.entities.model import EmbeddingInputType
from dify_plugin.entities.model.text_embedding import EmbeddingUsage, TextEmbeddingResult
from dify_plugin.errors.model import InvokeBadRequestError
from textmine_client import EMBED, ModelAccess, invalid, request, valid_text


class TextMineEmbedding(ModelAccess, TextEmbeddingModel):
    def get_num_tokens(self, model, credentials, texts):
        # Planning estimate only. Do not send text or spend money on tokenizer queries.
        # Two special tokens are added per passage. The API meters actual MPNet tokens.
        if model != EMBED or not isinstance(texts, list):
            raise InvokeBadRequestError("Expected a list of TextMine embedding inputs.")
        return [len(valid_text(text).strip().encode("utf-8")) + 2 for text in texts]

    def _invoke(self, model, credentials, texts, user=None, input_type=EmbeddingInputType.DOCUMENT):
        if model != EMBED or not isinstance(texts, list) or not 1 <= len(texts) <= 32:
            raise InvokeBadRequestError("Embed 1 to 32 passages in a single bounded batch.")
        if not isinstance(input_type, EmbeddingInputType):
            raise InvokeBadRequestError("Select query or document embedding.")
        start = monotonic()
        result = request(
            credentials,
            EMBED,
            {
                "input": [valid_text(t) for t in texts],
                "input_type": input_type.value,
                "dimensions": 768,
                "encoding_format": "float",
            },
        )
        data, usage = result.get("data"), result.get("usage")
        if (
            result.get("object") != "list"
            or not isinstance(data, list)
            or len(data) != len(texts)
            or not isinstance(usage, dict)
            or set(usage) != {"prompt_tokens", "total_tokens"}
        ):
            invalid()
        tokens = usage["prompt_tokens"]
        if (
            type(tokens) is not int
            or not 3 * len(texts) <= tokens <= min(4096, 384 * len(texts))
            or type(usage["total_tokens"]) is not int
            or usage["total_tokens"] != tokens
        ):
            invalid()
        vectors = [None] * len(texts)
        for item in data:
            if not isinstance(item, dict) or item.get("object") != "embedding":
                invalid()
            index, vector = item.get("index"), item.get("embedding")
            if (
                type(index) is not int
                or not 0 <= index < len(texts)
                or vectors[index] is not None
                or not isinstance(vector, list)
                or len(vector) != 768
                or any(type(n) not in (float, int) or not -1.00001 <= n <= 1.00001 for n in vector)
                or not math.isclose(math.fsum(n * n for n in vector), 1, abs_tol=1e-5)
            ):
                invalid()
            vectors[index] = vector
        unit, price = Decimal("0.000001"), Decimal("0.20")
        return TextEmbeddingResult(
            model=model,
            embeddings=vectors,
            usage=EmbeddingUsage(
                tokens=tokens,
                total_tokens=tokens,
                unit_price=price,
                price_unit=unit,
                total_price=price * unit * tokens,
                currency="USD",
                latency=monotonic() - start,
            ),
        )
