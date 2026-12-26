from typing import Optional
from datetime import date
from pydantic import BaseModel, ConfigDict, Field


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=6, max_length=72)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ClubBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    short_name: str


class ManagerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    club: Optional[ClubBrief] = None

class PlayerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    position: str
    rating: int
    birth_date: date
    is_starter: bool


class ClubSummary(BaseModel):
    id: int
    name: str
    short_name: str
    average_rating: float
    has_manager: bool


class ClubDetail(BaseModel):
    id: int
    name: str
    short_name: str
    formation: Optional[str]
    average_rating: float
    manager: Optional[str]
    players: list[PlayerOut]


class TakeClubRequest(BaseModel):
    club_id: int

class FormationOut(BaseModel):
    name: str
    requirements: dict[str, int]


class LineupOut(BaseModel):
    formation: Optional[str]
    automatic: bool
    players: list[PlayerOut]


class LineupRequest(BaseModel):
    formation: str
    player_ids: list[int] = Field(min_length=5, max_length=5)

class SeasonOut(BaseModel):
    id: int
    year: int
    current_round: int
    total_rounds: int
    finished: bool


class StandingRowOut(BaseModel):
    position: int
    club: ClubBrief
    played: int
    wins: int
    draws: int
    losses: int
    goals_for: int
    goals_against: int
    goal_difference: int
    points: int


class FixtureOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    round: int
    home_club: ClubBrief
    away_club: ClubBrief
    home_goals: Optional[int]
    away_goals: Optional[int]
    played: bool


class MatchEventOut(BaseModel):
    second: float
    club_id: int
    side: str
    type: str
    path: Optional[list[int]] = None
    slot: Optional[int] = None
    outcome: Optional[str] = None
    style: Optional[str] = None
    ball_to: Optional[str] = None

class LineupSlotOut(BaseModel):
    slot: int
    player_id: int
    first_name: str
    last_name: str
    position: str
    rating: int

class FixtureDetail(FixtureOut):
    events: list[MatchEventOut]
    home_lineup: list[LineupSlotOut]
    away_lineup: list[LineupSlotOut]