#!/usr/bin/env python3
"""Generate a word list for manual recording of test vocabulary.

This script outputs a list of common D&D-related words that you can record
to bootstrap the Kenku Voice clip database.

Usage:
    python scripts/create_test_vocab.py > wordlist.txt
    python scripts/create_test_vocab.py --categories
"""

import argparse


# Common words organized by category for D&D roleplay
VOCABULARY = {
    "greetings": [
        "hello",
        "goodbye",
        "greetings",
        "farewell",
        "welcome",
        "friend",
        "stranger",
    ],
    "affirmations": [
        "yes",
        "no",
        "maybe",
        "perhaps",
        "indeed",
        "certainly",
        "never",
        "always",
    ],
    "combat": [
        "attack",
        "defend",
        "run",
        "hide",
        "help",
        "danger",
        "enemy",
        "fight",
        "retreat",
        "charge",
    ],
    "directions": [
        "left",
        "right",
        "forward",
        "back",
        "up",
        "down",
        "here",
        "there",
        "follow",
        "wait",
    ],
    "locations": [
        "tavern",
        "inn",
        "castle",
        "dungeon",
        "forest",
        "cave",
        "town",
        "village",
        "road",
        "river",
    ],
    "objects": [
        "gold",
        "silver",
        "sword",
        "shield",
        "potion",
        "map",
        "key",
        "door",
        "chest",
        "treasure",
    ],
    "creatures": [
        "dragon",
        "goblin",
        "orc",
        "troll",
        "skeleton",
        "zombie",
        "wolf",
        "bear",
        "rat",
        "spider",
    ],
    "emotions": [
        "good",
        "bad",
        "happy",
        "sad",
        "angry",
        "scared",
        "brave",
        "careful",
        "quiet",
        "loud",
    ],
    "actions": [
        "look",
        "listen",
        "search",
        "take",
        "give",
        "open",
        "close",
        "speak",
        "stop",
        "go",
    ],
    "questions": [
        "who",
        "what",
        "where",
        "when",
        "why",
        "how",
        "which",
    ],
    "numbers": [
        "one",
        "two",
        "three",
        "four",
        "five",
        "six",
        "seven",
        "eight",
        "nine",
        "ten",
    ],
    "common_phrases": [
        "i",
        "you",
        "we",
        "they",
        "the",
        "a",
        "is",
        "are",
        "was",
        "will",
        "can",
        "not",
        "this",
        "that",
        "it",
        "and",
        "or",
        "but",
        "if",
        "then",
    ],
}


def get_all_words() -> list[str]:
    """Get all words from all categories, sorted alphabetically."""
    all_words = set()
    for words in VOCABULARY.values():
        all_words.update(words)
    return sorted(all_words)


def print_by_category() -> None:
    """Print words organized by category."""
    for category, words in VOCABULARY.items():
        print(f"\n=== {category.upper()} ===")
        for word in sorted(words):
            print(f"  [ ] {word}")


def print_recording_guide() -> None:
    """Print a guide for recording the vocabulary."""
    all_words = get_all_words()

    print("=" * 60)
    print("KENKU VOICE - Test Vocabulary Recording Guide")
    print("=" * 60)
    print()
    print(f"Total words to record: {len(all_words)}")
    print()
    print("RECORDING TIPS:")
    print("- Use a quiet environment")
    print("- Speak clearly and consistently")
    print("- Leave a small pause before and after each word")
    print("- Save each word as: clips/<word>/<word>_001_<speaker>.wav")
    print("- Or save flat: clips/<word>.wav")
    print()
    print("RECOMMENDED TOOLS:")
    print("- QuickTime Player (built into macOS)")
    print("- Audacity (free, cross-platform)")
    print("- Audio Hijack / Fission (Rogue Amoeba)")
    print()
    print("=" * 60)
    print("WORD LIST (alphabetical)")
    print("=" * 60)
    print()

    for i, word in enumerate(all_words, 1):
        print(f"{i:3}. [ ] {word}")


def main():
    parser = argparse.ArgumentParser(
        description="Generate vocabulary list for Kenku Voice recording"
    )
    parser.add_argument(
        "--categories",
        action="store_true",
        help="Print words organized by category",
    )
    parser.add_argument(
        "--simple",
        action="store_true",
        help="Print just the words, one per line",
    )
    parser.add_argument(
        "--count",
        action="store_true",
        help="Print just the word count",
    )

    args = parser.parse_args()

    if args.count:
        print(len(get_all_words()))
    elif args.simple:
        for word in get_all_words():
            print(word)
    elif args.categories:
        print_by_category()
    else:
        print_recording_guide()


if __name__ == "__main__":
    main()
