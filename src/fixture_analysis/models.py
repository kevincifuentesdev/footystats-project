from pydantic import BaseModel
from typing import Optional, List


class PreviousMatch(BaseModel):
    """Represents a previous match between two teams."""
    id: int
    date_unix: int
    team_a_goals: int
    team_b_goals: int


class PreviousMatchResult(BaseModel):
    """Aggregated results from previous head-to-head matches."""
    totalMatches: int
    team_a_wins: int
    team_b_wins: int
    draw: int


class BettingStats(BaseModel):
    """Betting statistics for head-to-head matches."""
    avg_goals: float
    bttsPercentage: int


class H2H(BaseModel):
    """Head-to-head statistics between two teams."""
    previous_matches_results: PreviousMatchResult
    betting_stats: BettingStats
    previous_matches_ids: List[PreviousMatch]


class MatchData(BaseModel):
    """Complete match data including teams, statistics, and head-to-head information."""
    homeID: Optional[int] = None
    awayID: Optional[int] = None
    date_unix: int
    home_name: str
    away_name: str
    stadium_name: str
    h2h: H2H
    competition_id: Optional[int] = None
    competition_name: Optional[str] = None
    team_a_home_form: Optional[str] = None
    team_b_away_form: Optional[str] = None
    team_a_local_average_goals: Optional[float] = None
    team_b_away_average_goals: Optional[float] = None
    pre_match_home_ppg: Optional[float] = None
    pre_match_away_ppg: Optional[float] = None


class MatchResponse(BaseModel):
    """API response wrapper for match data."""
    success: bool
    data: MatchData