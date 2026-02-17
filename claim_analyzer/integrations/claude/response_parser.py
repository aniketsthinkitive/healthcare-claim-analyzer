import logging

logger = logging.getLogger(__name__)


def parse_structured_response(message, response_type: str) -> dict:
    """
    Parse Claude's tool-use response into a structured dict.
    
    The response contains tool_use content blocks with the structured data.
    """
    result = {"findings": [], "summary": ""}

    for block in message.content:
        if block.type == "tool_use":
            result = block.input
            break
        elif block.type == "text":
            if not result.get("summary"):
                result["summary"] = block.text

    return result
