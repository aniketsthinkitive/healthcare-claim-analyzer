from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class LLMResponse:
    """Normalized LLM response — provider-agnostic."""

    tool_name: str = ""
    tool_input: dict = field(default_factory=dict)
    text: str = ""
    model: str = ""
    provider: str = ""
    usage: dict = field(default_factory=dict)


class BaseLLMClient(ABC):
    """
    Abstract base for LLM provider clients used in healthcare claim analysis.

    Every provider must implement call_with_tools(). The method receives
    provider-agnostic prompt content and tool definitions in Anthropic-style
    schema format. The provider is responsible for:
      1. Converting tool schemas to its own format if needed
      2. Making the API call
      3. Parsing its response into an LLMResponse
    """

    provider_name: str = ""

    @abstractmethod
    def call_with_tools(
        self,
        *,
        system: str,
        prompt: str,
        tools: list[dict],
        max_tokens: int = 4096,
    ) -> LLMResponse:
        """Send a prompt with tool definitions and return a normalized response."""
        ...

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Return the model identifier string."""
        ...
