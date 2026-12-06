from datetime import date
from typing import Optional

from sqlalchemy import String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class League(Base):
    __tablename__ = "league"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    level: Mapped[int] = mapped_column(default=1)

    clubs: Mapped[list["Club"]] = relationship(back_populates="league")


class Club(Base):
    __tablename__ = "club"
    id: Mapped[int] = mapped_column(primary_key=True)
    league_id: Mapped[int] = mapped_column(ForeignKey("league.id"))
    name: Mapped[str] = mapped_column(String(100))
    short_name: Mapped[str] = mapped_column(String(10))
    reputation: Mapped[int] = mapped_column(default=50)        
    budget: Mapped[int] = mapped_column(default=1_000_000)
    stadium_capacity: Mapped[int] = mapped_column(default=10_000)

    league: Mapped["League"] = relationship(back_populates="clubs")
    players: Mapped[list["Player"]] = relationship(back_populates="club")

class Player(Base):
    __tablename__ = "player"
    id: Mapped[int] = mapped_column(primary_key=True)
    club_id: Mapped[Optional[int]] = mapped_column(ForeignKey("club.id"))
    first_name: Mapped[str] = mapped_column(String(50))
    last_name: Mapped[str] = mapped_column(String(50))
    birth_date: Mapped[date]
    position: Mapped[str] = mapped_column(String(2))
    preferred_foot: Mapped[str] = mapped_column(String(1), default="R")  
    potential: Mapped[int] = mapped_column(default=10)         

    club: Mapped[Optional["Club"]] = relationship(back_populates="players")