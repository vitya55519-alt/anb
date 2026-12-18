from datetime import datetime, timezone
from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .waifu_models import Base


class UserCharacterRelationship(Base):
    __tablename__ = "user_character_relationships"
    __table_args__ = (
        UniqueConstraint("user_id", "character_id", name="uq_user_character_relationship"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    character_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)

    relationship_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    trust_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    intimacy_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    # V3.9.1 hidden relationship dimensions. These are never shown as raw numbers to users.
    familiarity_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    continuity_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    connection_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    # V3.50.0: the per-character relationship *path* — a swing axis from
    # romance (negative) to debauchery (positive), clamped to [-100, 100].
    # Quest route answers nudge it; it colors the chat tone and gates the
    # boldest spicy content (still behind adult_confirmed + level). This is a
    # distinct dimension from intimacy_score (closeness growth), never shown as
    # a raw number to the user. Auto-migrated by services/db.py.
    path_axis: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    # V3.55.6: the user's chosen manner for premium characters — 'tender' /
    # 'passionate' / None (not chosen yet). Colors the chat tone and picks the
    # photo expression pool. Auto-migrated by services/db.py.
    persona_style: Mapped[str | None] = mapped_column(String(16), nullable=True)
    # V3.59.5: the user's pick of her relationship status for this game
    # (mar_single / mar_boyfriend / mar_married / mar_divorced / mar_open, None
    # = her default). Bends the chat voice. Auto-migrated by services/db.py.
    marital_status: Mapped[str | None] = mapped_column(String(16), nullable=True)
    sub_scenario: Mapped[str | None] = mapped_column(String(32), nullable=True)  # V3.73.7: завязка под семейным положением
    # V3.116.1: «🎭 Партнёр участвует в диалоге» — off by default; 'secret' | 'watching'. Auto-migrated.
    npc_partner_enabled: Mapped[bool | None] = mapped_column(Boolean, default=False, nullable=True)
    npc_partner_mode: Mapped[str | None] = mapped_column(String(10), default='secret', nullable=True)
    persuasion_turns: Mapped[int | None] = mapped_column(Integer, nullable=True)   # V3.73.8: «Уговоры -> Сдача»
    persuasion_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    shock_json: Mapped[str | None] = mapped_column(Text, nullable=True)   # V3.116.29: «первые 5 сообщений в шоке»
    # V3.74.1: owner-only «От лица девушки»: he plays her, the AI plays the man he picked
    pov_mode: Mapped[str | None] = mapped_column(String(12), nullable=True)      # None/'default' | 'as_girl'
    ai_male_role: Mapped[str | None] = mapped_column(String(24), nullable=True)
    ai_male_trait: Mapped[str | None] = mapped_column(String(24), nullable=True)
    pov_since: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # V3.62.0: the path he chose at the level-3 fork — 'romance' / 'passion' /
    # None (not chosen yet). Picks level names, perks, tone and scenes.
    # Auto-migrated by services/db.py.
    branch: Mapped[str | None] = mapped_column(String(16), nullable=True)
    # V3.167.14: уровень раскрепощённости в режиме «Без цензуры 18+» (1-10).
    # Отдельно для каждой героини. Влияет на степень обнажения на фото (для публичных мест)
    # и стиль общения. Повышается за действия и за персики (Premium = 10).
    # Auto-migrated by services/db.py.
    spicy_confidence_level: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    # V3.167.14 этап 6: счётчик «очков раскрепощённости» (сообщение +1, генерация фото +3).
    # Пороги пересчитываются в services/spicy_confidence.py; уровень никогда не падает.
    # Auto-migrated by services/db.py.
    spicy_confidence_progress: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    stage: Mapped[str] = mapped_column(String(32), default="stranger", nullable=False)

    first_interaction_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_interaction_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_distinct_day: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    total_messages: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    active_days: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    consecutive_days: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class RelationshipEvent(Base):
    __tablename__ = "relationship_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_character_id: Mapped[int] = mapped_column(
        ForeignKey("user_character_relationships.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    event_type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    relationship_delta: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    trust_delta: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    intimacy_delta: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), nullable=False)


class RelationshipMilestone(Base):
    __tablename__ = "relationship_milestones"
    __table_args__ = (
        UniqueConstraint("user_character_id", "milestone_key", name="uq_relationship_milestone"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_character_id: Mapped[int] = mapped_column(
        ForeignKey("user_character_relationships.id", ondelete="CASCADE"),
        index=True, nullable=False,
    )
    milestone_key: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    metadata_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    achieved_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), nullable=False)
