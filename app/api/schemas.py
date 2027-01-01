from typing import Literal, Optional
from datetime import date
from pydantic import BaseModel, ConfigDict, Field


MentalityName = Literal["attack", "control", "defense"]
PositionName = Literal["GK", "DF", "MF", "FW"]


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
    kit: str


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
    fitness: int
    birth_date: date


class LineupPlayerOut(PlayerOut):
    lineup_position: str
    lineup_rating: int


class ClubSummary(BaseModel):
    id: int
    name: str
    short_name: str
    kit: str
    average_rating: float
    has_manager: bool


class ClubDetail(BaseModel):
    id: int
    name: str
    short_name: str
    kit: str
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
    mentality: str
    players: list[LineupPlayerOut]


class LineupPlayerIn(BaseModel):
    id: int
    position: PositionName


class LineupRequest(BaseModel):
    formation: str
    players: list[LineupPlayerIn] = Field(min_length=5, max_length=5)
    mentality: Optional[MentalityName] = None


class MentalityChange(BaseModel):
    mentality: MentalityName
    second: float = Field(ge=0, lt=240)


class SubstitutionIn(BaseModel):
    player_out: int
    player_in: Optional[int] = None
    second: float = Field(ge=0, lt=240)


class ScorerOut(BaseModel):
    position: int
    player_id: int
    first_name: str
    last_name: str
    club: ClubBrief
    goals: int
    assists: int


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
    live: bool = False
    home_kit: str
    away_kit: str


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
    fitness: int
    fitness_end: int

class SubstitutionOut(BaseModel):
    side: str
    slot: int
    player_id: int
    first_name: str
    last_name: str
    position: str
    rating: int
    fitness: int
    fitness_end: int
    requested: float
    second: Optional[float]


class FixtureDetail(FixtureOut):
    home_mentality: Optional[str] = None
    away_mentality: Optional[str] = None
    clock: float = 0
    events: list[MatchEventOut]
    home_lineup: list[LineupSlotOut]
    away_lineup: list[LineupSlotOut]
    substitutions: list[SubstitutionOut] = []