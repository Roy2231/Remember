"""The contract every LLM provider implements."""


class LLMError(Exception):
    """A provider could not produce a reply (bad config, HTTP error, empty answer)."""


class LLMProvider:
    """One way of reaching a language model.

    Subclass it, set ``name``, implement ``complete`` and call
    ``llm.register_provider(MyProvider())``. See docs/extending.md.
    """

    #: Short lowercase identifier, used in model ids such as ``"ollama:llama3.2"``.
    name = ""

    def is_configured(self):
        """True when the provider has what it needs (usually an API key) to be called."""
        return True

    def models(self):
        """Models to offer in the dashboard: ``[{"model": "...", "label": "..."}]``."""
        return []

    async def complete(self, *, model, system, prompt, purpose="chat"):
        """Return the model's text reply to ``prompt`` under the ``system`` instructions.

        ``purpose`` is ``"chat"``, ``"scorer"`` or ``"extractor"``; providers may use
        it to pick different settings, and can ignore it.
        """
        raise NotImplementedError
