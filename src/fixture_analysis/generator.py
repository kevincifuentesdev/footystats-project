from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from .models import MatchData


REVIEW_TEAM_A_HOME_FORM = "[REVIEW_TEAM_A_HOME_FORM]"
REVIEW_TEAM_B_AWAY_FORM = "[REVIEW_TEAM_B_AWAY_FORM]"
REVIEW_TEAM_A_LOCAL_AVG_GOALS = "[REVIEW_TEAM_A_LOCAL_AVG_GOALS]"
REVIEW_TEAM_B_AWAY_AVG_GOALS = "[REVIEW_TEAM_B_AWAY_AVG_GOALS]"
REVIEW_LEAGUE = "[REVIEW_LEAGUE]"
REVIEW_LAST_RESULT = "[REVIEW_LAST_RESULT]"


def _format_last_result(data: MatchData) -> str:
    """Format the most recent match result between two teams."""
    previous = data.h2h.previous_matches_ids
    if not previous:
        return REVIEW_LAST_RESULT
    latest = max(previous, key=lambda m: m.date_unix)
    return f"{data.home_name} {latest.team_a_goals}-{latest.team_b_goals} {data.away_name}"


def _format_date(timestamp: int) -> str:
    """Convert UNIX timestamp to formatted date string (DD/MM/YYYY)."""
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).strftime("%d/%m/%Y")


def _fallback(value: Optional[str], placeholder: str) -> str:
    """Return value if not None, otherwise return placeholder."""
    return value if value is not None else placeholder


def _fallback_float(value: Optional[float], placeholder: str) -> str:
    """Format float to 2 decimals if not None, otherwise return placeholder."""
    return f"{value:.2f}" if value is not None else placeholder


def _ppg_to_form(ppg: Optional[float]) -> Optional[str]:
    """Convert points per game to Spanish form description."""
    if ppg is None:
        return None
    if ppg <= 0.60:
        return "forma muy pobre"
    if ppg <= 1.20:
        return "forma pobre"
    if ppg <= 1.80:
        return "forma aceptable"
    if ppg <= 2.19:
        return "buena forma"
    return "forma excelente"


def generate_fixture_analysis_from_dict(
    match_data: Dict[str, Any],
    league_name: Optional[str] = None,
    competition_type: Optional[str] = None,
) -> str:
    """Generate fixture analysis text from a raw match dictionary.

    Args:
        match_data: Raw match dictionary from the FootyStats API.
        league_name: Pre-resolved league name (from league_map).
        competition_type: Competition type (e.g. 'Cup', 'League').

    Returns:
        Formatted analysis text in Spanish.
    """
    data = MatchData.model_validate(match_data)
    return _build_analysis(data, league_name, competition_type)


def _build_analysis(
    data: MatchData,
    league_name: Optional[str],
    competition_type: Optional[str],
) -> str:
    """Build the fixture analysis text from parsed MatchData."""
    h2h = data.h2h
    prev = h2h.previous_matches_results
    previous_matches = h2h.previous_matches_ids

    match_date = _format_date(data.date_unix)
    team_a = data.home_name
    team_b = data.away_name
    last_result = _format_last_result(data)

    total_matches = prev.totalMatches
    team_a_wins = prev.team_a_wins
    team_b_wins = prev.team_b_wins
    draws = prev.draw

    team_a_home_form = _fallback(
        _ppg_to_form(data.pre_match_home_ppg), REVIEW_TEAM_A_HOME_FORM
    )
    team_b_away_form = _fallback(
        _ppg_to_form(data.pre_match_away_ppg), REVIEW_TEAM_B_AWAY_FORM
    )

    average_goals = h2h.betting_stats.avg_goals
    btts_percentage = h2h.betting_stats.bttsPercentage

    league = _fallback(
        data.competition_name or league_name, REVIEW_LEAGUE
    )

    team_a_local_ppg = _fallback_float(
        data.pre_match_home_ppg, REVIEW_TEAM_A_LOCAL_AVG_GOALS
    )
    team_b_away_ppg = _fallback_float(
        data.pre_match_away_ppg, REVIEW_TEAM_B_AWAY_AVG_GOALS
    )

    is_cup = competition_type == "Cup"

    if not previous_matches:
        result = (
            f"El {match_date}, {team_a} recibe a {team_b} en el/la {league}.\n\n"
            f"Estos dos equipos nunca se han enfrentado anteriormente en "
            f"competiciones domésticas según nuestra base de datos y no "
            f"disponemos de estadísticas de enfrentamientos directos previos "
            f"que mostrar."
        )
        if not is_cup:
            result += (
                f"\n\nSin embargo, en la temporada actual {team_a} muestra un "
                f"rendimiento {team_a_home_form} en casa, mientras que "
                f"{team_b} está teniendo un rendimiento {team_b_away_form} "
                f"como visitante. En términos estadísticos puros, {team_a} ha "
                f"promediado {team_a_local_ppg} puntos por partido como local "
                f"y {team_b} ha sumado {team_b_away_ppg} puntos por partido "
                f"como visitante."
            )
        return result

    result = (
        f"El {match_date}, {team_a} y {team_b} vivirán un nuevo duelo en "
        f"el/la {league}. La última vez que se encontraron, el partido "
        f"finalizó con el siguiente resultado: {last_result}.\n\n"
        f"Estos 2 equipos se han visto las caras {total_matches} veces en "
        f"las últimas temporadas según nuestros datos.\n\n"
        f"De los {total_matches} encuentros anteriores, {team_a} ha ganado "
        f"{team_a_wins} partidos, mientras que {team_b} ha ganado "
        f"{team_b_wins} partidos. {draws} de esos partidos acabaron en empate."
    )

    if not is_cup:
        result += (
            f"\n\n{team_a} está en una {team_a_home_form} en casa, "
            f"mientras que {team_b} llega con una {team_b_away_form} "
            f"fuera de casa."
        )

    result += (
        f"\n\nLos anteriores partidos entre {team_a} y {team_b}, han "
        f"promediado {average_goals} goles y el BTTS ha ocurrido en el "
        f"{btts_percentage}% de encuentros."
    )

    if not is_cup:
        result += (
            f"\n\nEn lo que llevamos de temporada en {league}, {team_a} "
            f"promedia {team_a_local_ppg} puntos por partido como local y "
            f"{team_b} promedia {team_b_away_ppg} puntos por partido como "
            f"visitante."
        )

    return result