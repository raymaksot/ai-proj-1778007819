import pytest
import io
import sys
from main import Flashcard, Deck, SM2, default_deck, show_stats

def test_flashcard_init():
    card = Flashcard(1, "front", "back")
    assert card.id == 1
    assert card.front == "front"
    assert card.back == "back"
    assert card.ease == 2.5
    assert card.interval == 0
    assert card.next_review_day == 0
    assert card.repetitions == 0
    assert card.last_quality is None

def test_deck_get_due_cards():
    cards = [
        Flashcard(1, "a", "b", next_review_day=0),
        Flashcard(2, "c", "d", next_review_day=5),
        Flashcard(3, "e", "f", next_review_day=3),
    ]
    deck = Deck(cards)
    due = deck.get_due_cards(3)
    assert len(due) == 2
    assert {c.id for c in due} == {1, 3}

def test_deck_stats_mastered():
    cards = [
        Flashcard(1, "a", "b", interval=30, repetitions=1),
        Flashcard(2, "c", "d", interval=10, repetitions=1),
        Flashcard(3, "e", "f", interval=0, repetitions=0),
    ]
    deck = Deck(cards)
    stats = deck.stats(current_day=0)
    assert stats["total_cards"] == 3
    assert stats["due_now"] == 3  # all next_review_day=0
    assert stats["total_reviews_so_far"] == 2
    assert stats["mastered_cards"] == 1  # only card 1 interval >=21

def test_sm2_invalid_quality_raises():
    card = Flashcard(1, "front", "back")
    with pytest.raises(ValueError, match="Quality must be 0-5"):
        SM2.calculate(card, quality=6, current_day=0)
    with pytest.raises(ValueError, match="Quality must be 0-5"):
        SM2.calculate(card, quality=-1, current_day=0)

def test_sm2_low_quality_resets():
    card = Flashcard(1, "front", "back", ease=2.5, interval=10, repetitions=3)
    SM2.calculate(card, quality=2, current_day=5)
    assert card.interval == 1
    assert card.repetitions == 0
    assert card.next_review_day == 6
    assert card.last_quality == 2
    assert card.ease == 2.5  # unchanged

def test_sm2_first_repetition_good():
    card = Flashcard(1, "front", "back")
    SM2.calculate(card, quality=4, current_day=10)
    assert card.interval == 1
    assert card.repetitions == 1
    assert card.next_review_day == 11
    assert card.ease > 2.5  # ease increased slightly

def test_sm2_second_repetition_good():
    card = Flashcard(1, "front", "back", repetitions=1, interval=1, ease=2.5)
    SM2.calculate(card, quality=5, current_day=20)
    assert card.interval == 6
    assert card.repetitions == 2
    assert card.next_review_day == 26
    # ease adjustment for perfect 5: increase by 0.1 - 0 = 0.1
    assert card.ease == pytest.approx(2.6, 0.001)

def test_sm2_subsequent_repetition_uses_ease_factor():
    card = Flashcard(1, "front", "back", repetitions=2, interval=6, ease=2.5)
    SM2.calculate(card, quality=4, current_day=30)
    expected_interval = round(6 * 2.5)  # 15
    assert card.interval == expected_interval
    assert card.repetitions == 3
    assert card.next_review_day == 30 + expected_interval
    # ease adjusted: +0.1 - (5-4)*(0.08 + (5-4)*0.02) = 0.1 - 1*(0.1) = 0.0 => remains 2.5
    assert card.ease == pytest.approx(2.5, 0.001)

def test_sm2_ease_floor():
    card = Flashcard(1, "a", "b", repetitions=1, interval=1, ease=1.3)
    SM2.calculate(card, quality=2, current_day=0)  # low quality resets, but ease not changed
    # check that after reset ease remains 1.3 (floor not triggered because we don't reduce)
    # Instead, test a sequence that tries to push ease below 1.3
    card.ease = 1.3
    card.repetitions = 2
    card.interval = 6
    # simulate worst quality that allows repetition (quality=3) so ease decreases
    SM2.calculate(card, quality=3, current_day=100)
    # quality=3 => ease adjustment = 0.1 - (5-3)*(0.08 + (5-3)*0.02) = 0.1 - 2*(0.08+0.04=0.12) = 0.1 - 0.24 = -0.14
    # new_ease = 1.3 - 0.14 = 1.16, floor 1.3
    assert card.ease == pytest.approx(1.3, 0.001)

def test_default_deck_returns_five_cards():
    deck = default_deck()
    assert len(deck.cards) == 5
    ids = {c.id for c in deck.cards}
    assert ids == {1, 2, 3, 4, 5}
    # check next_review_day default is 0
    assert all(c.next_review_day == 0 for c in deck.cards)

def test_show_stats_prints_correct_info():
    deck = default_deck()
    captured_output = io.StringIO()
    sys.stdout = captured_output
    show_stats(deck, current_day=0)
    sys.stdout = sys.__stdout__
    output = captured_output.getvalue()
    assert "Total cards: 5" in output
    assert "Cards due today: 5" in output
    assert "Total reviews performed: 0" in output
    assert "Cards with interval ≥ 21 days (mastered?): 0" in output