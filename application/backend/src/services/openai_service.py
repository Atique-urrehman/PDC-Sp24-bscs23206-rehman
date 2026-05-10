import asyncio
import logging
from typing import Dict, Any, Optional
from openai import OpenAI, OpenAIError
from pathlib import Path
from dotenv import load_dotenv
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

env_path = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(env_path)

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


class CircuitBreaker:
    def __init__(self, failure_threshold: int = 3, recovery_timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN

    def can_call(self) -> bool:
        if self.state == "CLOSED":
            return True
        elif self.state == "OPEN":
            if self._should_attempt_reset():
                self.state = "HALF_OPEN"
                return True
            return False
        elif self.state == "HALF_OPEN":
            return True
        return False

    def record_success(self):
        self.failure_count = 0
        self.state = "CLOSED"
        logger.info("Circuit breaker reset to CLOSED after successful call")

    def record_failure(self):
        self.failure_count += 1
        self.last_failure_time = asyncio.get_event_loop().time()
        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"
            logger.warning(f"Circuit breaker activated (OPEN) after {self.failure_count} failures")
        else:
            logger.warning(f"Circuit breaker failure count: {self.failure_count}")

    def _should_attempt_reset(self) -> bool:
        if self.last_failure_time is None:
            return True
        elapsed = asyncio.get_event_loop().time() - self.last_failure_time
        return elapsed >= self.recovery_timeout


circuit_breaker = CircuitBreaker()


async def generate_challenge_with_ai_async(difficulty: str) -> Dict[str, Any]:
    """
    Async wrapper for OpenAI challenge generation with fault tolerance.
    """
    if not circuit_breaker.can_call():
        logger.warning("Circuit breaker is OPEN, returning fallback response")
        return {
            "message": "AI service temporarily unavailable",
            "fallback": True
        }

    logger.info(f"Starting OpenAI request for {difficulty} difficulty challenge")

    try:
        # Wrap the synchronous OpenAI call in asyncio.to_thread for async compatibility
        response = await asyncio.wait_for(
            asyncio.to_thread(_call_openai_sync, difficulty),
            timeout=5.0
        )

        circuit_breaker.record_success()
        logger.info("OpenAI request completed successfully")
        return response

    except asyncio.TimeoutError:
        logger.error("OpenAI request timed out after 5 seconds")
        circuit_breaker.record_failure()
        return {
            "message": "AI service temporarily unavailable",
            "fallback": True
        }

    except Exception as e:
        logger.error(f"OpenAI request failed: {str(e)}")
        circuit_breaker.record_failure()
        return {
            "message": "AI service temporarily unavailable",
            "fallback": True
        }


def _call_openai_sync(difficulty: str) -> Dict[str, Any]:
    """
    Synchronous OpenAI call (runs in thread).
    """
    system_prompt = """You are an expert coding challenge creator.
    Your task is to generate a unique coding question with multiple choice answers every time.
    The question must match the requested difficulty level and should not repeat the same challenge text.

    For easy questions: use basic syntax and simple programming concepts.
    For medium questions: use intermediate concepts like loops, functions, arrays, objects, or basic algorithms.
    For hard questions: use advanced concepts like recursion, algorithms, data structures, optimization, or design patterns.

    Return only valid JSON with these fields:
    {
        "title": "The question title",
        "options": ["Option 1", "Option 2", "Option 3", "Option 4"],
        "correct_answer_id": 0,
        "explanation": "Detailed explanation of why the correct answer is right"
    }

    Do not include any extra text, markdown, or commentary outside the JSON object.
    """

    response = client.chat.completions.create(
        model="gpt-3.5-turbo-0125",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Generate a {difficulty} difficulty coding challenge. Use a fresh new question each time."}
        ],
        temperature=0.8
    )

    import json
    content = response.choices[0].message.content
    if isinstance(content, dict):
        challenge_data = content
    else:
        challenge_data = json.loads(content.strip())

    required_fields = ["title", "options", "correct_answer_id", "explanation"]
    for field in required_fields:
        if field not in challenge_data:
            raise ValueError(f"Missing required field: {field}")

    return challenge_data