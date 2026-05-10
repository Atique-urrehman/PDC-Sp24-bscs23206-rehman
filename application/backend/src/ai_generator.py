import os
import json
import random
from pathlib import Path

from openai import OpenAI
from typing import Dict, Any
from dotenv import load_dotenv

env_path = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(env_path)

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

fallback_challenges = {
    "easy": [
        {
            "title": "Basic Python List Operation",
            "options": [
                "my_list.append(5)",
                "my_list.add(5)",
                "my_list.push(5)",
                "my_list.insert(5)",
            ],
            "correct_answer_id": 0,
            "explanation": "In Python, append() is the correct method to add an element to the end of a list."
        },
        {
            "title": "Simple JavaScript Loop",
            "options": [
                "for (let i = 0; i < 5; i++) {}",
                "for i in range(5): {}",
                "while (i < 5) {}",
                "repeat 5 times {}",
            ],
            "correct_answer_id": 0,
            "explanation": "In JavaScript, the for loop syntax uses let i = 0; i < 5; i++ to iterate five times."
        }
    ],
    "medium": [
        {
            "title": "Array Filtering in JavaScript",
            "options": [
                "myArray.filter(x => x > 10)",
                "myArray.map(x => x > 10)",
                "myArray.reduce((a, x) => x > 10)",
                "myArray.sort((a, b) => a > 10)",
            ],
            "correct_answer_id": 0,
            "explanation": "filter() returns a new array with only values greater than 10."
        },
        {
            "title": "Python Dictionary Access",
            "options": [
                "value = my_dict['key']",
                "value = my_dict.key",
                "value = my_dict.get_key('key')",
                "value = my_dict.item('key')",
            ],
            "correct_answer_id": 0,
            "explanation": "In Python, my_dict['key'] is the correct way to access a value by its dictionary key."
        }
    ],
    "hard": [
        {
            "title": "JavaScript Promise Chaining",
            "options": [
                "fetch(url).then(response => response.json()).then(data => console.log(data))",
                "fetch(url, response => response.json()).then(data => console.log(data))",
                "fetch(url).json().then(data => console.log(data))",
                "fetch(url).then(data => console.log(response.json()))",
            ],
            "correct_answer_id": 0,
            "explanation": "The correct promise chain first calls fetch(), then response.json() inside the first then, then uses data in the second then."
        },
        {
            "title": "Python Recursion Base Case",
            "options": [
                "if n == 0: return 1",
                "if n > 0: return factorial(n - 1)",
                "return factorial(n - 1)",
                "if n == 1: factorial(n)",
            ],
            "correct_answer_id": 0,
            "explanation": "A recursion base case should return a value when n == 0 to stop the recursive calls."
        }
    ]
}


def get_fallback_challenge(difficulty: str) -> Dict[str, Any]:
    return random.choice(fallback_challenges.get(difficulty, fallback_challenges["easy"]))


def generate_challenge_with_ai(difficulty: str) -> Dict[str, Any]:
    """
    Synchronous wrapper for backward compatibility.
    Now uses the async service internally.
    """
    import asyncio
    try:
        # Run the async function in a new event loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(generate_challenge_with_ai_async(difficulty))
        loop.close()

        # If it's a fallback response, return a proper challenge instead
        if result.get("fallback"):
            return get_fallback_challenge(difficulty)

        return result

    except Exception as e:
        print("Async wrapper failed, using fallback challenge:", e)
        return get_fallback_challenge(difficulty)


async def generate_challenge_with_ai_async(difficulty: str) -> Dict[str, Any]:
    """
    Async version using the fault-tolerant service.
    """
    from .services.openai_service import generate_challenge_with_ai_async as service_call
    return await service_call(difficulty)