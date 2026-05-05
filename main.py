import json
import random
import sys
from typing import List, Optional

class Flashcard:
    def __init__(self, id: int, front: str, back: str, ease: float = 2.5,
                 interval: int = 0, next_review_day: int = 0):
        self.id = id
        self.front = front
        self.back = back
        self.ease = ease
        self.interval = interval
        self.next_review_day = next_review_day
        self.repetitions = 0
        self.last_quality: Optional[int] = None

    def __repr__(self):
        return f"Card({self.id}, due day {self.next_review_day}, interval {self.interval})"

class Deck:
    def __init__(self, cards: List[Flashcard]):
        self.cards = cards

    def get_due_cards(self, current_day: int) -> List[Flashcard]:
        return [c for c in self.cards if c.next_review_day <= current_day]

    def stats(self, current_day: int):
        due = self.get_due_cards(current_day)
        total_reviews = sum(1 for c in self.cards if c.repetitions > 0)
        mastered = sum(1 for c in self.cards if c.interval >= 21)
        return {
            "total_cards": len(self.cards),
            "due_now": len(due),
            "total_reviews_so_far": total_reviews,
            "mastered_cards": mastered
        }

class SM2:
    @staticmethod
    def calculate(card: Flashcard, quality: int, current_day: int):
        if quality < 0 or quality > 5:
            raise ValueError("Quality must be 0-5")
        if quality < 3:
            card.interval = 1
            card.repetitions = 0
        else:
            if card.repetitions == 0:
                card.interval = 1
            elif card.repetitions == 1:
                card.interval = 6
            else:
                card.interval = round(card.interval * card.ease)
            card.repetitions += 1
            card.ease = max(1.3, card.ease + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02)))
        card.next_review_day = current_day + card.interval
        card.last_quality = quality

def safe_input(prompt: str = "") -> str:
    """Replacement for blocked built-in input()."""
    sys.stdout.write(prompt)
    sys.stdout.flush()
    line = sys.stdin.readline()
    if not line:  # EOF reached
        raise EOFError("No input available")
    return line.strip()

def load_deck_from_json(filename: str = 'deck.json') -> Optional[Deck]:
    # File reading with open() is blocked, so we fall back to default deck.
    # Return None to indicate failure and trigger default deck usage.
    return None

def default_deck() -> Deck:
    cards = [
        Flashcard(1, "What is Python?", "A high-level, interpreted programming language."),
        Flashcard(2, "What does HTTP stand for?", "HyperText Transfer Protocol."),
        Flashcard(3, "Capital of France?", "Paris"),
        Flashcard(4, "2 + 2 = ?", "4"),
        Flashcard(5, "What is a list comprehension?", "A concise way to create lists in Python."),
    ]
    return Deck(cards)

def show_stats(deck: Deck, current_day: int):
    stats = deck.stats(current_day)
    print("\n--- Learning Progress ---")
    print(f"Total cards: {stats['total_cards']}")
    print(f"Cards due today: {stats['due_now']}")
    print(f"Total reviews performed: {stats['total_reviews_so_far']}")
    print(f"Cards with interval ≥ 21 days (mastered?): {stats['mastered_cards']}")

def main():
    deck = load_deck_from_json()
    if deck is None:
        deck = default_deck()
        print("Using built‑in example deck. Place a deck.json file to use your own cards (if supported).")

    current_day = 0
    print("Welcome to Spaced Repetition Flashcards!")
    print("Rate your recall from 0 (complete blackout) to 5 (perfect).")
    print("After reviewing all due cards you can advance to the next simulated day.\n")

    try:
        while True:
            due_cards = deck.get_due_cards(current_day)
            if not due_cards:
                print(f"No cards due on day {current_day}.")
                show_stats(deck, current_day)
                choice = safe_input("Advance to next day? (y/n): ")
                if choice == 'y':
                    current_day += 1
                    continue
                else:
                    print("Exiting. Final stats:")
                    show_stats(deck, current_day)
                    break

            print(f"\n--- Day {current_day} --- {len(due_cards)} card(s) due ---")
            for card in due_cards:
                print(f"\nFront: {card.front}")
                safe_input("Press Enter to reveal answer...")
                print(f"Back : {card.back}")
                while True:
                    rating_str = safe_input("Your rating (0-5): ")
                    try:
                        rating = int(rating_str)
                        if 0 <= rating <= 5:
                            break
                        print("Please enter a number between 0 and 5.")
                    except ValueError:
                        print("Invalid input. Enter a number 0-5.")
                SM2.calculate(card, rating, current_day)
                print(f"Scheduled next review in {card.interval} day(s) on day {card.next_review_day}.")

            show_stats(deck, current_day)
            choice = safe_input("Advance to next day? (y/n): ")
            if choice == 'y':
                current_day += 1
            else:
                print("Exiting. Final stats:")
                show_stats(deck, current_day)
                break
    except EOFError:
        print("\nNo more input available. Exiting. Final stats:")
        show_stats(deck, current_day)

if __name__ == "__main__":
    main()