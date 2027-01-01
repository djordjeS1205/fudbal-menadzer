from datetime import date
from typing import Optional

from sqlalchemy import String, ForeignKey, false
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.kits import COLORS, match_colors
from app.db.base import Base


class League(Base):
    __tablename__ = "league"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))

    clubs: Mapped[list["Club"]] = relationship(back_populates="league")


class Club(Base):
    __tablename__ = "club"
    id: Mapped[int] = mapped_column(primary_key=True)
    league_id: Mapped[int] = mapped_column(ForeignKey("league.id"))
    name: Mapped[str] = mapped_column(String(100))
    short_name: Mapped[str] = mapped_column(String(10))
    formation: Mapped[Optional[str]] = mapped_column(String(5))
    mentality: Mapped[str] = mapped_column(String(10), default="control", server_default="control")
    color: Mapped[str] = mapped_column(String(10), default="white", server_default="white")
    league: Mapped["League"] = relationship(back_populates="clubs")
    players: Mapped[list["Player"]] = relationship(back_populates="club")
    manager: Mapped[Optional["Manager"]] = relationship(back_populates="club")

    @property
    def kit(self):
        return COLORS[self.color]

class Player(Base):
    __tablename__ = "player"
    id: Mapped[int] = mapped_column(primary_key=True)
    club_id: Mapped[Optional[int]] = mapped_column(ForeignKey("club.id"))
    first_name: Mapped[str] = mapped_column(String(50))
    last_name: Mapped[str] = mapped_column(String(50))
    birth_date: Mapped[date]
    position: Mapped[str] = mapped_column(String(2))
    rating: Mapped[int] = mapped_column(default=10)
    lineup_position: Mapped[Optional[str]] = mapped_column(String(2))
    fitness: Mapped[int] = mapped_column(default=100, server_default="100")
    club: Mapped[Optional["Club"]] = relationship(back_populates="players")

class Season(Base):
    __tablename__ = "season"
    id: Mapped[int] = mapped_column(primary_key=True)
    league_id: Mapped[int] = mapped_column(ForeignKey("league.id"))
    year: Mapped[int]
    current_round: Mapped[int] = mapped_column(default=1)

    league: Mapped["League"] = relationship()
    fixtures: Mapped[list["Fixture"]] = relationship(back_populates="season")


class Fixture(Base):
    __tablename__ = "fixture"
    id: Mapped[int] = mapped_column(primary_key=True)
    season_id: Mapped[int] = mapped_column(ForeignKey("season.id"))
    round: Mapped[int]
    home_club_id: Mapped[int] = mapped_column(ForeignKey("club.id"))
    away_club_id: Mapped[int] = mapped_column(ForeignKey("club.id"))
    home_goals: Mapped[Optional[int]]
    away_goals: Mapped[Optional[int]]
    played: Mapped[bool] = mapped_column(default=False)
    live: Mapped[bool] = mapped_column(default=False, server_default=false())
    seed: Mapped[Optional[int]]
    clock: Mapped[int] = mapped_column(default=0, server_default="0")
    home_mentality: Mapped[Optional[str]] = mapped_column(String(10))
    away_mentality: Mapped[Optional[str]] = mapped_column(String(10))
    events: Mapped[list["FixtureEvent"]] = relationship(
        back_populates="fixture", order_by="FixtureEvent.id", cascade="all, delete-orphan"
    )
    lineups: Mapped[list["FixtureLineup"]] = relationship(back_populates="fixture", order_by="FixtureLineup.slot")
    substitutions: Mapped[list["MatchSubstitution"]] = relationship(
        back_populates="fixture", order_by="MatchSubstitution.id", cascade="all, delete-orphan"
    )
    season: Mapped["Season"] = relationship(back_populates="fixtures")
    home_club: Mapped["Club"] = relationship(foreign_keys=[home_club_id])
    away_club: Mapped["Club"] = relationship(foreign_keys=[away_club_id])

    @property
    def home_kit(self):
        return COLORS[match_colors(self.home_club.color, self.away_club.color)[0]]

    @property
    def away_kit(self):
        return COLORS[match_colors(self.home_club.color, self.away_club.color)[1]]

class Manager(Base):
    __tablename__ = "manager"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    club_id: Mapped[Optional[int]] = mapped_column(ForeignKey("club.id"), unique=True)

    club: Mapped[Optional["Club"]] = relationship(back_populates="manager")

class FixtureEvent(Base):
    __tablename__ = "match_event"
    id: Mapped[int] = mapped_column(primary_key=True)
    fixture_id: Mapped[int] = mapped_column(ForeignKey("fixture.id"))
    time: Mapped[int]
    club_id: Mapped[int] = mapped_column(ForeignKey("club.id"))
    type: Mapped[str] = mapped_column(String(20))
    path: Mapped[Optional[str]] = mapped_column(String(30))
    slot: Mapped[Optional[int]]
    outcome: Mapped[Optional[str]] = mapped_column(String(10))
    style: Mapped[Optional[str]] = mapped_column(String(10))
    ball_to: Mapped[Optional[str]] = mapped_column(String(10))
    fixture: Mapped["Fixture"] = relationship(back_populates="events")

class MatchSubstitution(Base):
    __tablename__ = "match_substitution"
    id: Mapped[int] = mapped_column(primary_key=True)
    fixture_id: Mapped[int] = mapped_column(ForeignKey("fixture.id"))
    club_id: Mapped[int] = mapped_column(ForeignKey("club.id"))
    slot: Mapped[int]
    player_id: Mapped[int] = mapped_column(ForeignKey("player.id"))
    requested: Mapped[int]
    time: Mapped[Optional[int]]
    fitness: Mapped[int]
    fitness_end: Mapped[int]

    fixture: Mapped["Fixture"] = relationship(back_populates="substitutions")
    player: Mapped["Player"] = relationship()

class FixtureLineup(Base):
    __tablename__ = "fixture_lineup"
    id: Mapped[int] = mapped_column(primary_key=True)
    fixture_id: Mapped[int] = mapped_column(ForeignKey("fixture.id"))
    club_id: Mapped[int] = mapped_column(ForeignKey("club.id"))
    slot: Mapped[int]
    player_id: Mapped[int] = mapped_column(ForeignKey("player.id"))
    position: Mapped[str] = mapped_column(String(2))
    fitness: Mapped[int] = mapped_column(default=100, server_default="100")
    fitness_end: Mapped[int] = mapped_column(default=100, server_default="100")

    fixture: Mapped["Fixture"] = relationship(back_populates="lineups")
    player: Mapped["Player"] = relationship()