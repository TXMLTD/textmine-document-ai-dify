from dify_plugin import ModelProvider
from textmine_client import validate


class TextMineProvider(ModelProvider):
    def validate_provider_credentials(self, credentials: dict) -> None:
        # Discovery is unmetered. A scoped key can enable just one of the two models.
        validate(credentials)
