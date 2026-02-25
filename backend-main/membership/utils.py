
import random
import uuid

CROCKFORD = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
VOWELS = "AEIOU"
CONSONANTS = "BCDFGHJKLMNPQRSTVWXYZ"


def generate_memorable_code():
    # Generate a pronounceable 4-letter chunk
    word = (
        random.choice(CONSONANTS) +
        random.choice(VOWELS) +
        random.choice(CONSONANTS)
    )

    # Secure suffix: 3 characters Base32 (Crockford-safe)
    num = uuid.uuid4().int
    suffix = ""
    for _ in range(3):
        num, r = divmod(num, 32)
        suffix += CROCKFORD[r]

    return f"{word}{suffix}"
