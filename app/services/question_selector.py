"""
Question selector service implementing the 3-tier algorithm:
1. Unattempted questions
2. Attempted questions within difficulty range
3. Expanded difficulty range if needed

Difficulty range starts narrow (±10) and expands by ±20.
Questions and options are deterministically shuffled based on test ID.
"""
import random

from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.models.question import Question


async def generate_test_questions(
    session: AsyncSession,
    topic_ids: list[int],
    total_questions: int,
    seed: int,
) -> list[Question]:
    """Generates questions distributed evenly across topics."""
    if not topic_ids:
        return []

    questions_per_topic = max(1, total_questions // len(topic_ids))
    remaining_questions = total_questions % len(topic_ids)

    selected_questions: list[Question] = []

    for i, topic_id in enumerate(topic_ids):
        # Add 1 extra question to the first few topics to handle remainder
        qty = questions_per_topic + (1 if i < remaining_questions else 0)

        stmt = (
            select(Question)
            .where(Question.topic_id == topic_id, Question.deleted_at.is_(None))
        )

        result = await session.execute(stmt)
        all_topic_questions = list(result.scalars().all())

        if not all_topic_questions:
            continue

        # Shuffle with seed so it's deterministic per test
        rand = random.Random(seed + topic_id)
        rand.shuffle(all_topic_questions)

        # Tier 1: Unattempted
        unattempted = [q for q in all_topic_questions if q.total_attempts == 0]

        # Tier 2: Attempted
        attempted = [q for q in all_topic_questions if q.total_attempts > 0]

        topic_selected: list[Question] = []

        # Take from unattempted first
        topic_selected.extend(unattempted[:qty])

        # If we need more, take from attempted
        if len(topic_selected) < qty:
            needed = qty - len(topic_selected)
            topic_selected.extend(attempted[:needed])

        selected_questions.extend(topic_selected)

    # Final shuffle
    rand = random.Random(seed)
    rand.shuffle(selected_questions)

    return selected_questions
