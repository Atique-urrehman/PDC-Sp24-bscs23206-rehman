import asyncio
import os
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent / "backend"
import sys
sys.path.insert(0, str(backend_path))

from src.services.openai_service import generate_challenge_with_ai_async, circuit_breaker

async def test_fault_tolerance():
    print("=== Fault Tolerance Test ===")

    # Test 1: Normal operation
    print("\n1. Testing normal operation...")
    try:
        result = await generate_challenge_with_ai_async('easy')
        if 'title' in result:
            print("✓ Normal call successful - got challenge with title")
        else:
            print("✗ Normal call failed - no title in response")
    except Exception as e:
        print(f"✗ Normal call exception: {e}")

    # Test 2: Simulate failures
    print("\n2. Testing circuit breaker with invalid key...")
    original_key = os.environ.get('OPENAI_API_KEY')
    os.environ['OPENAI_API_KEY'] = 'sk-invalid-key-for-testing'

    for i in range(5):
        try:
            result = await generate_challenge_with_ai_async('easy')
            is_fallback = result.get('fallback', False)
            print(f"Call {i+1}: Circuit={circuit_breaker.state}, Fallback={is_fallback}")
        except Exception as e:
            print(f"Call {i+1}: Exception - {e}")

    # Restore key
    if original_key:
        os.environ['OPENAI_API_KEY'] = original_key

    # Test 3: Recovery
    print("\n3. Testing recovery after fixing key...")
    await asyncio.sleep(1)  # Brief pause
    try:
        result = await generate_challenge_with_ai_async('easy')
        if 'title' in result and not result.get('fallback'):
            print("✓ Recovery successful - got real challenge")
        else:
            print("✗ Recovery failed - still getting fallback")
    except Exception as e:
        print(f"✗ Recovery exception: {e}")

    print("\n=== Test Complete ===")

if __name__ == "__main__":
    asyncio.run(test_fault_tolerance())