# TextMine Document AI provider privacy

Dify receives and manages the regional API key. The plugin passes the key in an HTTPS Authorization header to the chosen host. It sends requests to `eu.documents.textmine.com` for Sweden Central or `us.documents.textmine.com` for East US. There is no failover to another region.

Credential validation requests the models enabled for the key. Indexing and search send text passages or a query to the embedding model. Reranking sends a question and candidate passages for scoring. TextMine processes these inputs with its own regional models. Neither operation calls an answer model. No Dify user identifier, workspace credential, external URL or billing information is required in the payload.

The adapter does not write inputs, responses or API keys to files, collect telemetry, or include remote response bodies in errors. TextMine keeps account, security, usage and billing records separately from the document content. See the [standalone data policy](https://documents.textmine.com/privacy) for service handling. Dify, its host, the configured vector database and downstream models have their own retention and access settings. Check those separately before sending sensitive information.

To disconnect, remove the credential in Dify and revoke the key at its regional Document AI account. Review stored knowledge-base content separately. For privacy questions contact [TextMine](mailto:support@textmine.com).
