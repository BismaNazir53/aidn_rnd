import json
from pathlib import Path
import sys

try:
    from logging_config import logger

except ImportError:
    project_root = Path().resolve()
    sys.path.append(str(project_root))
    
    from logging_config import logger


async def format_health_response(health_data: dict | str) -> str:
    """Format health response for WhatsApp display."""
    logger.debug("Formatting health response")
    
    if isinstance(health_data, str):
        logger.debug("Response is plain text, returning as-is")
        return health_data
    
    try:
        parts = []
        if health_data.get("intent"):
            parts.append(f"💭 {health_data['intent']}")
        if health_data.get("response"):
            parts.append(f"\n📋 {health_data['response']}")
        if health_data.get("follow_up"):
            parts.append(f"\n🤔 {health_data['follow_up']}")
        if health_data.get("disclaimer"):
            parts.append(f"\n⚠️ *Disclaimer:* {health_data['disclaimer']}")
        if health_data.get("menu_hint"):
            parts.append(f"\n📝 {health_data['menu_hint']}")
        
        formatted = "\n".join(parts) if parts else "I understand your health concern. Please provide more details."
        logger.debug("Response formatted successfully")
        return formatted
    
    except Exception as e:
        logger.error(f"Error formatting health response: {e}")
        return str(health_data.get("response", "Thank you for sharing your health concern."))


async def parse_assistant_response(response_text: str) -> dict | str:
    """Parse assistant response, handling JSON and text formats."""
    logger.debug("Parsing assistant response")
    cleaned_text = response_text.strip()
    
    # Log the first 100 chars of response for debugging
    logger.debug(f"Response preview: {cleaned_text[:100]}...")
    
    # Try to parse as JSON
    if cleaned_text.startswith('{'):
        try:
            data = json.loads(cleaned_text)
            logger.debug("Successfully parsed as JSON")
            return data
        except json.JSONDecodeError as e:
            logger.debug(f"JSON parsing failed: {e}")
            # Continue to other parsing attempts
    
    # Try to extract JSON from markdown code blocks
    if '```' in cleaned_text:
        try:
            start_idx = cleaned_text.find('{')
            end_idx = cleaned_text.rfind('}') + 1
            if start_idx != -1 and end_idx > start_idx:
                json_str = cleaned_text[start_idx:end_idx]
                data = json.loads(json_str)
                logger.debug("Successfully extracted JSON from code blocks")
                return data
        except (json.JSONDecodeError, ValueError) as e:
            logger.debug(f"Code block extraction failed: {e}")
    
    logger.debug("Response is plain text, returning as string")
    return cleaned_text