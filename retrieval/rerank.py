"""Translate TextMine's index-only response into Dify's source-bound documents."""

from dify_plugin import RerankModel
from dify_plugin.entities.model.rerank import RerankDocument, RerankResult
from dify_plugin.errors.model import InvokeBadRequestError
from textmine_client import RERANK, ModelAccess, invalid, request, valid_text


class TextMineRerank(ModelAccess, RerankModel):
    def _invoke(self, model, credentials, query, docs, score_threshold=None, top_n=None, user=None):
        if model != RERANK or not isinstance(docs, list) or not 1 <= len(docs) <= 32:
            raise InvokeBadRequestError("Rank 1 to 32 passages per search.")
        if top_n is not None and (type(top_n) is not int or top_n < 1):
            raise InvokeBadRequestError("Use a positive number of results.")
        if score_threshold is not None and (
            type(score_threshold) not in (int, float) or not 0 <= score_threshold <= 1
        ):
            raise InvokeBadRequestError("Use a threshold between zero and one.")
        count = min(top_n or len(docs), len(docs))
        result = request(
            credentials,
            RERANK,
            {
                "query": valid_text(query),
                "documents": [valid_text(d) for d in docs],
                "top_n": count,
                "return_documents": False,
            },
        )
        rows, usage = result.get("results"), result.get("usage")
        if (
            not isinstance(rows, list)
            or len(rows) != count
            or usage != {"search_units": 1}
            or type(usage["search_units"]) is not int
        ):
            invalid()
        ranked, seen, previous = [], set(), 1.0
        for item in rows:
            if not isinstance(item, dict) or set(item) != {"index", "relevance_score"}:
                invalid()
            index, score = item["index"], item["relevance_score"]
            if (
                type(index) is not int
                or not 0 <= index < len(docs)
                or index in seen
                or type(score) not in (float, int)
                or not 0 <= score <= previous
            ):
                invalid()
            seen.add(index)
            previous = score
            if score_threshold is None or score >= score_threshold:
                ranked.append(RerankDocument(index=index, text=docs[index], score=score))
        return RerankResult(model=model, docs=ranked)
