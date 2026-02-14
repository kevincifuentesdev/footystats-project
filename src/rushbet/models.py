"""
Modelos de datos para la API de Rushbet usando Pydantic.
"""
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from datetime import datetime


@dataclass
class RushbetOutcome:
    """Representa un resultado posible de una apuesta."""

    id: int
    label: str
    english_label: str
    odds: int
    outcome_type: str
    status: str
    line: Optional[int] = None
    participant: Optional[str] = None
    participant_id: Optional[int] = None
    odds_fractional: Optional[str] = None
    odds_american: Optional[str] = None

    @property
    def decimal_odds(self) -> float:
        """Convierte las odds de formato entero (odds * 1000) a decimal."""
        return self.odds / 1000

    @classmethod
    def from_api_response(cls, data: Dict[str, Any]) -> "RushbetOutcome":
        """Crea una instancia desde la respuesta de la API."""
        return cls(
            id=data.get("id", 0),
            label=data.get("label", ""),
            english_label=data.get("englishLabel", ""),
            odds=data.get("odds", 0),
            outcome_type=data.get("type", ""),
            status=data.get("status", ""),
            line=data.get("line"),
            participant=data.get("participant"),
            participant_id=data.get("participantId"),
            odds_fractional=data.get("oddsFractional"),
            odds_american=data.get("oddsAmerican"),
        )


@dataclass
class RushbetBetOffer:
    """Representa una oferta de apuesta."""

    id: int
    event_id: int
    criterion_id: int
    criterion_label: str
    criterion_english_label: str
    bet_offer_type_id: int
    bet_offer_type_name: str
    bet_offer_type_english_name: str
    outcomes: List[RushbetOutcome]
    closed: Optional[datetime] = None
    tags: List[str] = field(default_factory=list)
    lifetime: Optional[str] = None

    @classmethod
    def from_api_response(cls, data: Dict[str, Any]) -> "RushbetBetOffer":
        """Crea una instancia desde la respuesta de la API."""
        criterion = data.get("criterion", {})
        bet_offer_type = data.get("betOfferType", {})

        closed_str = data.get("closed")
        closed_dt = None
        if closed_str:
            try:
                closed_dt = datetime.fromisoformat(closed_str.replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                pass

        outcomes = [
            RushbetOutcome.from_api_response(o) for o in data.get("outcomes", [])
        ]

        return cls(
            id=data.get("id", 0),
            event_id=data.get("eventId", 0),
            criterion_id=criterion.get("id", 0),
            criterion_label=criterion.get("label", ""),
            criterion_english_label=criterion.get("englishLabel", ""),
            bet_offer_type_id=bet_offer_type.get("id", 0),
            bet_offer_type_name=bet_offer_type.get("name", ""),
            bet_offer_type_english_name=bet_offer_type.get("englishName", ""),
            outcomes=outcomes,
            closed=closed_dt,
            tags=data.get("tags", []),
            lifetime=criterion.get("lifetime"),
        )

    def is_match_result(self) -> bool:
        """Verifica si es una apuesta de resultado final (1X2)."""
        return (
            self.bet_offer_type_id == 2
            and self.criterion_english_label == "Full Time"
        )

    def is_over_under(self) -> bool:
        """Verifica si es una apuesta de más/menos (Over/Under)."""
        return self.bet_offer_type_id == 6

    def is_total_goals(self) -> bool:
        """Verifica si es una apuesta de total de goles."""
        return (
            self.is_over_under()
            and self.criterion_english_label == "Total Goals"
            and self.lifetime == "FULL_TIME"
        )

    def is_total_goals_1st_half(self) -> bool:
        """Verifica si es una apuesta de total de goles en la primera parte."""
        return (
            self.is_over_under()
            and self.criterion_english_label == "Total Goals - 1st Half"
        )

    def is_total_goals_2nd_half(self) -> bool:
        """Verifica si es una apuesta de total de goles en la segunda parte."""
        return (
            self.is_over_under()
            and self.criterion_english_label == "Total Goals - 2nd Half"
        )

    def is_total_corners(self) -> bool:
        """Verifica si es una apuesta de total de corners."""
        return (
            self.is_over_under()
            and self.criterion_english_label == "Total Corners"
            and self.lifetime == "FULL_TIME"
        )

    def is_btts(self) -> bool:
        """Verifica si es una apuesta de ambos equipos marcan (BTTS)."""
        return self.criterion_english_label == "Both Teams To Score"

    def is_btts_1st_half(self) -> bool:
        """Verifica si es una apuesta de BTTS en la primera parte."""
        return self.criterion_english_label == "Both Teams To Score - 1st Half"

    def is_btts_2nd_half(self) -> bool:
        """Verifica si es una apuesta de BTTS en la segunda parte."""
        return self.criterion_english_label == "Both Teams To Score - 2nd Half"

    def get_line_value(self) -> Optional[float]:
        """Obtiene el valor de la línea (para Over/Under)."""
        if self.outcomes and self.outcomes[0].line is not None:
            return self.outcomes[0].line / 1000
        return None


@dataclass
class RushbetEvent:
    """Representa un evento/partido en Rushbet."""

    id: int
    name: str
    english_name: str
    home_name: str
    away_name: str
    start: datetime
    group: str
    group_id: int
    sport: str
    state: str
    path: List[Dict[str, Any]] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)

    @property
    def league_term_key(self) -> Optional[str]:
        """Obtiene el term_key de la liga desde el path."""
        if len(self.path) >= 3:
            return self.path[-1].get("termKey")
        return None

    @property
    def country_term_key(self) -> Optional[str]:
        """Obtiene el term_key del país desde el path."""
        if len(self.path) >= 2:
            return self.path[-2].get("termKey")
        return None

    @classmethod
    def from_api_response(cls, data: Dict[str, Any]) -> "RushbetEvent":
        """Crea una instancia desde la respuesta de la API."""
        start_str = data.get("start", "")
        start_dt = datetime.now()
        if start_str:
            try:
                start_dt = datetime.fromisoformat(start_str.replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                pass

        return cls(
            id=data.get("id", 0),
            name=data.get("name", ""),
            english_name=data.get("englishName", ""),
            home_name=data.get("homeName", ""),
            away_name=data.get("awayName", ""),
            start=start_dt,
            group=data.get("group", ""),
            group_id=data.get("groupId", 0),
            sport=data.get("sport", ""),
            state=data.get("state", ""),
            path=data.get("path", []),
            tags=data.get("tags", []),
        )


@dataclass
class RushbetMatch:
    """Representa un partido con su evento y ofertas de apuesta."""

    event: RushbetEvent
    bet_offers: List[RushbetBetOffer]

    @classmethod
    def from_api_response(cls, data: Dict[str, Any]) -> "RushbetMatch":
        """Crea una instancia desde la respuesta de la API."""
        event_data = data.get("event", {})
        bet_offers_data = data.get("betOffers", [])

        event = RushbetEvent.from_api_response(event_data)
        bet_offers = [RushbetBetOffer.from_api_response(bo) for bo in bet_offers_data]

        return cls(event=event, bet_offers=bet_offers)

    def get_match_result_odds(self) -> Optional[Dict[str, float]]:
        """Obtiene las cuotas de resultado final (1X2)."""
        for bo in self.bet_offers:
            if bo.is_match_result():
                result: Dict[str, float] = {}
                for outcome in bo.outcomes:
                    if outcome.outcome_type == "OT_ONE":
                        result["home"] = outcome.decimal_odds
                    elif outcome.outcome_type == "OT_CROSS":
                        result["draw"] = outcome.decimal_odds
                    elif outcome.outcome_type == "OT_TWO":
                        result["away"] = outcome.decimal_odds
                return result if result else None
        return None

    def get_btts_odds(self) -> Optional[Dict[str, float]]:
        """Obtiene las cuotas de ambos equipos marcan."""
        for bo in self.bet_offers:
            if bo.is_btts():
                result: Dict[str, float] = {}
                for outcome in bo.outcomes:
                    if outcome.outcome_type == "OT_YES":
                        result["yes"] = outcome.decimal_odds
                    elif outcome.outcome_type == "OT_NO":
                        result["no"] = outcome.decimal_odds
                return result if result else None
        return None

    def get_btts_1st_half_odds(self) -> Optional[Dict[str, float]]:
        """Obtiene las cuotas de ambos equipos marcan en la primera parte."""
        for bo in self.bet_offers:
            if bo.is_btts_1st_half():
                result: Dict[str, float] = {}
                for outcome in bo.outcomes:
                    if outcome.outcome_type == "OT_YES":
                        result["yes"] = outcome.decimal_odds
                    elif outcome.outcome_type == "OT_NO":
                        result["no"] = outcome.decimal_odds
                return result if result else None
        return None

    def get_btts_2nd_half_odds(self) -> Optional[Dict[str, float]]:
        """Obtiene las cuotas de ambos equipos marcan en la segunda parte."""
        for bo in self.bet_offers:
            if bo.is_btts_2nd_half():
                result: Dict[str, float] = {}
                for outcome in bo.outcomes:
                    if outcome.outcome_type == "OT_YES":
                        result["yes"] = outcome.decimal_odds
                    elif outcome.outcome_type == "OT_NO":
                        result["no"] = outcome.decimal_odds
                return result if result else None
        return None

    def get_over_under_odds(self, line: float = 2.5) -> Optional[Dict[str, float]]:
        """Obtiene las cuotas de más/menos goles para una línea específica."""
        for bo in self.bet_offers:
            if bo.is_total_goals():
                line_value = bo.get_line_value()
                if line_value == line:
                    result: Dict[str, float] = {}
                    for outcome in bo.outcomes:
                        if outcome.outcome_type == "OT_OVER":
                            result["over"] = outcome.decimal_odds
                        elif outcome.outcome_type == "OT_UNDER":
                            result["under"] = outcome.decimal_odds
                    return result if result else None
        return None

    def get_over_under_1st_half_odds(self, line: float = 0.5) -> Optional[Dict[str, float]]:
        """Obtiene las cuotas de más/menos goles de la primera parte para una línea específica."""
        for bo in self.bet_offers:
            if bo.is_total_goals_1st_half():
                line_value = bo.get_line_value()
                if line_value == line:
                    result: Dict[str, float] = {}
                    for outcome in bo.outcomes:
                        if outcome.outcome_type == "OT_OVER":
                            result["over"] = outcome.decimal_odds
                        elif outcome.outcome_type == "OT_UNDER":
                            result["under"] = outcome.decimal_odds
                    return result if result else None
        return None

    def get_over_under_2nd_half_odds(self, line: float = 0.5) -> Optional[Dict[str, float]]:
        """Obtiene las cuotas de más/menos goles de la segunda parte para una línea específica."""
        for bo in self.bet_offers:
            if bo.is_total_goals_2nd_half():
                line_value = bo.get_line_value()
                if line_value == line:
                    result: Dict[str, float] = {}
                    for outcome in bo.outcomes:
                        if outcome.outcome_type == "OT_OVER":
                            result["over"] = outcome.decimal_odds
                        elif outcome.outcome_type == "OT_UNDER":
                            result["under"] = outcome.decimal_odds
                    return result if result else None
        return None

    def get_corners_over_under_odds(self, line: float = 8.5) -> Optional[Dict[str, float]]:
        """Obtiene las cuotas de más/menos corners para una línea específica."""
        for bo in self.bet_offers:
            if bo.is_total_corners():
                line_value = bo.get_line_value()
                if line_value == line:
                    result: Dict[str, float] = {}
                    for outcome in bo.outcomes:
                        if outcome.outcome_type == "OT_OVER":
                            result["over"] = outcome.decimal_odds
                        elif outcome.outcome_type == "OT_UNDER":
                            result["under"] = outcome.decimal_odds
                    return result if result else None
        return None


@dataclass
class RushbetGroup:
    """Representa un grupo/liga en la estructura de Rushbet."""

    id: int
    name: str
    english_name: str
    term_key: str
    sport: Optional[str] = None
    event_count: int = 0
    bo_count: int = 0
    subgroups: List["RushbetGroup"] = field(default_factory=list)

    @classmethod
    def from_api_response(cls, data: Dict[str, Any]) -> "RushbetGroup":
        """Crea una instancia desde la respuesta de la API."""
        subgroups = [
            cls.from_api_response(g) for g in data.get("groups", [])
        ]

        return cls(
            id=data.get("id", 0),
            name=data.get("name", ""),
            english_name=data.get("englishName", ""),
            term_key=data.get("termKey", ""),
            sport=data.get("sport"),
            event_count=data.get("eventCount", 0),
            bo_count=data.get("boCount", 0),
            subgroups=subgroups,
        )

    def find_league_by_term_key(self, term_key: str) -> Optional["RushbetGroup"]:
        """Busca una liga por su term_key recursivamente."""
        if self.term_key == term_key:
            return self
        for subgroup in self.subgroups:
            found = subgroup.find_league_by_term_key(term_key)
            if found:
                return found
        return None

    def get_all_leagues(self) -> List["RushbetGroup"]:
        """Obtiene todas las ligas (nodos hoja) recursivamente."""
        leagues: List[RushbetGroup] = []
        if not self.subgroups and self.sport == "FOOTBALL":
            leagues.append(self)
        for subgroup in self.subgroups:
            leagues.extend(subgroup.get_all_leagues())
        return leagues


@dataclass
class RushbetOddsData:
    """Estructura para almacenar las cuotas extraídas de un partido."""

    event_id: int
    home_team: str
    away_team: str
    start_time: datetime
    league: str
    home_odds: Optional[float] = None
    draw_odds: Optional[float] = None
    away_odds: Optional[float] = None
    btts_yes_odds: Optional[float] = None
    btts_no_odds: Optional[float] = None
    over_25_odds: Optional[float] = None
    under_25_odds: Optional[float] = None
    over_15_odds: Optional[float] = None
    under_15_odds: Optional[float] = None
    over_35_odds: Optional[float] = None
    under_35_odds: Optional[float] = None

    @classmethod
    def from_match(cls, match: RushbetMatch) -> "RushbetOddsData":
        """Crea una instancia desde un RushbetMatch."""
        match_result = match.get_match_result_odds()
        btts = match.get_btts_odds()
        over_under_25 = match.get_over_under_odds(2.5)
        over_under_15 = match.get_over_under_odds(1.5)
        over_under_35 = match.get_over_under_odds(3.5)

        return cls(
            event_id=match.event.id,
            home_team=match.event.home_name,
            away_team=match.event.away_name,
            start_time=match.event.start,
            league=match.event.group,
            home_odds=match_result.get("home") if match_result else None,
            draw_odds=match_result.get("draw") if match_result else None,
            away_odds=match_result.get("away") if match_result else None,
            btts_yes_odds=btts.get("yes") if btts else None,
            btts_no_odds=btts.get("no") if btts else None,
            over_25_odds=over_under_25.get("over") if over_under_25 else None,
            under_25_odds=over_under_25.get("under") if over_under_25 else None,
            over_15_odds=over_under_15.get("over") if over_under_15 else None,
            under_15_odds=over_under_15.get("under") if over_under_15 else None,
            over_35_odds=over_under_35.get("over") if over_under_35 else None,
            under_35_odds=over_under_35.get("under") if over_under_35 else None,
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convierte a diccionario para exportación."""
        return {
            "rushbet_event_id": self.event_id,
            "rushbet_home_team": self.home_team,
            "rushbet_away_team": self.away_team,
            "rushbet_start_time": self.start_time.isoformat() if self.start_time else None,
            "rushbet_league": self.league,
            "rushbet_home_odds": self.home_odds,
            "rushbet_draw_odds": self.draw_odds,
            "rushbet_away_odds": self.away_odds,
            "rushbet_btts_yes": self.btts_yes_odds,
            "rushbet_btts_no": self.btts_no_odds,
            "rushbet_over_25": self.over_25_odds,
            "rushbet_under_25": self.under_25_odds,
            "rushbet_over_15": self.over_15_odds,
            "rushbet_under_15": self.under_15_odds,
            "rushbet_over_35": self.over_35_odds,
            "rushbet_under_35": self.under_35_odds,
        }
