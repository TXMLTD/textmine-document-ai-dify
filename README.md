# TextMine Document AI for Dify

Use TextMine Document Embed v5 to index text in Dify and TextMine Document Rerank v3 to rank passages against a question. Dify stores the index. You choose the model that writes the answer.

## Access and cost

The adapter is free. Successful embedding and reranking requests are metered. If you already have a funded regional Document AI key, use it in Dify. A TextMine workspace login, free connector or model provider key cannot fund these calls.

[Get a prepaid API key](https://documents.textmine.com/credits) for Sweden Central or East US. Sign in with a personal or work Microsoft account, buy a one-time US$10 pack plus applicable tax through Stripe, then choose **Create API key**. No Azure subscription is required. Keep the key in Dify’s credential store. The first 24 hours allow up to US$2 of usage from the pack. [Check prices and limits](https://documents.textmine.com/pricing).

## Connect

1. Ask your Dify administrator to approve the provider and the [processing policy](PRIVACY.md). Use a trusted package and keep signature checks enabled. A package built from source has no Dify Marketplace signature.
2. Open Dify's model provider settings and select **TextMine Document AI**. Choose **Sweden Central (EU)** or **East US** to match the credential. Enter only the regional API key in the secret field. Saving credentials checks `GET /v1/models` without submitting any text or incurring a retrieval charge. Scoped credentials can permit just one model.
3. In a new test knowledge base, choose **TextMine Document Embed v5**. Index two short synthetic passages such as “Invoices are payable within thirty days.” and “Delivery is by courier.” Use the same model for indexing and search. Rebuild the index if you switch embedding models.
4. Enable **TextMine Document Rerank v3** on the retrieval step. Ask “When is payment due?” The invoice passage should rank first. Start with a small candidate set. TextMine returns ranked indices and scores. The plugin maps each index back to the original text in Dify.

## Limits and billing

| Model | Accepted input | Meter |
| --- | --- | --- |
| `textmine/document-embed-v1` | 768 dimensions, 384 tokens per input including special tokens, 4,096 tokens total. The provider advertises 10 chunks per batch so even full chunks fit. The API permits up to 32 smaller inputs. | USD 0.20 per million actual input tokens |
| `textmine/document-rerank-v1` | A question up to 128 tokens and 1–32 passages. All scored windows, including repeated query tokens, must fit 4,096 tokens. | USD 0.20 per 1,000 successful searches |

Each API body must fit 64 KiB. The local embedding token estimate counts UTF-8 bytes plus two special tokens. It is conservative for common text. The service uses its own tokenizer for billing. Actual rerank charges appear on the Document AI account. Dify's rerank response has no price field. Filter thresholds apply after scoring. The plugin never truncates or automatically retries an over-limit request.

Use a dedicated key so you can revoke Dify access independently. Ordinary keys share the regional account balance. The key owner pays for successful calls through the associated account. Avoid automatic retries after ambiguous failures. A Dify workflow can also incur separate storage or answer-model fees.

## Network and support

Only the selected regional host receives authenticated requests. The adapter uses `/v1/models`, `/v1/embeddings` and `/v1/rerank`. It cannot read your TextMine workspace, request documents, change payment details or select another host. Read the [privacy notice](PRIVACY.md) and [service prices](https://documents.textmine.com/pricing) before use.

Both models send user content to TextMine for processing. Use only passages approved for the chosen region. The provider accepts text, with no file upload or URL input. Each request uses one HTTPS connection with certificate verification, a 95-second socket timeout and a 1 MiB response limit. The plugin does not follow redirects or retry. Errors omit server bodies, document content and credentials. TextMine meters the connected account. The plugin has no checkout, money transfer, refund or account management functionality.

## Build from source

The [provider source](https://github.com/TXMLTD/textmine-document-ai-dify) contains the adapter, configuration, icon and these instructions. In the repository root, use the [Dify CLI](https://github.com/langgenius/dify-plugin-daemon/releases) to package a clean checkout.

```sh
dify plugin package . -o ../textmine-document-ai-0.1.2.difypkg
dify plugin checksum ../textmine-document-ai-0.1.2.difypkg
```

The runner uses Python 3.12 and the pinned SDK in `requirements.txt`. Keep credentials in Dify's credential store. Never add a key to the checkout or to a build. See the [service guide](https://documents.textmine.com/guide) for request examples.

Contact [TextMine support](mailto:support@textmine.com) with the provider version, region and error category. Leave out keys, documents and personal data.

Copyright © 2026 TextMine Limited. All rights reserved.
