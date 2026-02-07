"""
Módulo para enriquecer datos de FootyStats con cuotas de Rushbet.
"""
from typing import Dict, List, Optional, Any, Set
from datetime import datetime, date
import asyncio
import re
from difflib import SequenceMatcher

from ..rushbet import RushbetService, RushbetMatch
from ..utilities import helper, config
from ..connection.api_client import APIClient


class RushbetEnricher:
    """Enriquece datos de FootyStats con cuotas de Rushbet."""

    TEAM_NAME_ALIASES: Dict[str, str] = {
        # ========== AUTOMATICALLY GENERATED (from generate_team_aliases.py) ==========
        "1. fc heidenheim 1846": "1. fc heidenheim",
        "ac milan": "ac milán",
        "acf fiorentina": "fiorentina",
        "adelaide united women": "adelaide united (f)",
        "alanyaspor": "antalyaspor",
        "athletic club bilbao": "athletic bilbao",
        "bayer 04 leverkusen": "bayer leverkusen",
        "borussia vfl mönchengladbach": "borussia mönchengladbach",
        "canberra united fc women": "canberra united (f)",
        "crystal palace fc": "crystal palace",
        "fc barcelona women": "fc barcelona (f)",
        "fc lorient": "lorient",
        "fc nantes": "nantes",
        "gaziantep fk": "gaziantep b.b.",
        "gençlerbirliği": "gençlerbirliği sk",
        "hellas verona fc": "hellas verona",
        "i̇stanbul başakşehir fk": "i̇stanbul başakşehir",
        "juventus fc": "juventus",
        "kasimpasa": "kasımpaşa",
        "le havre ac": "le havre",
        "manchester city fc": "manchester city",
        "manchester united fc": "manchester united",
        "melbourne victory women": "melbourne victory (f)",
        "newcastle united fc": "newcastle united",
        "nottingham forest fc": "nottingham forest",
        "paris fc": "parís fc",
        "real avilés cf": "real madrid (f)",
        "real madrid cf": "real madrid",
        "real madrid femenino": "real madrid (f)",
        "real sociedad women": "real sociedad (f)",
        "sevilla fc": "sevilla",
        "sv werder bremen": "werder bremen",
        "toulouse fc": "toulouse",
        "tsg 1899 hoffenheim": "tsg hoffenheim",
        "us cremonese": "cremonese",
        "valencia cf": "valencia",
        "villarreal cf": "villarreal",
        "wellington phoenix fc women": "wellington phoenix fc (f)",
        "western sydney wanderers women": "western sydney wanderers (f)",
        
        # ========== MANUAL ADDITIONS - Copa de la Reina (Spain Women) ==========
        # Levante Las Planas / Badalona (club relocated and renamed)
        "badalona w": "levante las planas",
        "badalona": "levante las planas",
        "fc levante las planas (f)": "levante las planas",
        "levante las planas (f)": "levante las planas",
        "fc levante las planas": "levante las planas",
        "levante badalona": "levante las planas",
        
        # ========== MANUAL ADDITIONS - French D1 Feminine ==========
        "paris women": "paris fc (f)",
        "psg women": "paris sg (f)",
        "dijon women": "dijon (f)",
        "nantes w": "nantes (f)",
        
        # ========== MANUAL ADDITIONS - Austria Bundesliga ==========
        "wattens": "wsg swarovski tirol",
        "wsg tirol": "wsg swarovski tirol",
        
        # ========== MANUAL ADDITIONS - Greece Super League ==========
        "kifisia": "kifisias",
    }

    LEAGUE_COUNTRY_MAP: Dict[str, Optional[str]] = {
        # International tournaments
        "champions_league": None,
        "conference_league": None,
        "europa_league": None,
        "copa_libertadores": None,
        "copa_sudamericana": None,
        "concacaf_champions_cup": None,
        "world_cup_2026": None,
        "world_cup_qualification_play_off": None,
        # Cup competitions - Spain
        "copa_del_rey": "spain",
        "copa_de_la_reina__w_": "spain",
        # Cup competitions - England
        "fa_cup": "england",
        "efl_cup": "england",
        # Cup competitions - Germany
        "dfb_pokal": "germany",
        # Cup competitions - Italy
        "coppa_italia": "italy",
        # Cup competitions - France
        "coupe_de_france": "france",
        # Cup competitions - Netherlands
        "knvb_beker": "netherlands",
        # Cup competitions - Portugal
        "taca_de_portugal": "portugal",
        # Cup competitions - Scotland
        "scottish_cup": "scotland",
        # Cup competitions - Belgium
        "beker_van_belgie": "belgium",
        # Cup competitions - Denmark
        "dbu_pokalen": "denmark",
        # Cup competitions - Turkey
        "turkiye_kupasi": "turkey",
        # Cup competitions - South America
        "copa_argentina": "argentina",
        "copa_chile": "chile",
        "copa_do_brasil": "brazil",
        "supercopa_do_brasil__w_": "brazil",
        "copa_conecta": None,
        # Cup competitions - Middle East
        "king_of_bahrain_cup": "bahrain",
        # Spain
        "la_liga": "spain",
        "la_liga_2": "spain",
        # England (premier_league also exists for Russia - use explicit tuples)
        "the_championship": "england",
        "league_one": "england",
        "league_two": "england",
        # Germany (bundesliga also exists for Austria - use explicit tuples)
        "2__bundesliga": "germany",
        # Italy
        "serie_a": "italy",
        "serie_b": "italy",
        # France
        "ligue_1": "france",
        "ligue_2": "france",
        # Netherlands
        "eredivisie": "netherlands",
        "eerste_divisie": "netherlands",
        # Portugal
        "primeira_liga": "portugal",
        "liga_2": "portugal",
        "liga_revelacao_u23": "portugal",
        # Scotland
        "scottish_premiership": "scotland",
        "championship": "scotland",
        # Belgium
        "jupiler_pro_league": "belgium",
        "challenger_pro_league": "belgium",
        # Poland
        "ekstraklasa": "poland",
        # Turkey
        "super_lig": "turkey",
        # Denmark
        "superligaen": "denmark",
        # Sweden
        "allsvenskan": "sweden",
        # Norway
        "eliteserien": "norway",
        # USA
        "mls": "usa",
        # Australia
        "a-league": "australia",
        "a-league__w_": "australia",
        # Saudi Arabia
        "professional_league": "saudi_arabia",

        # South America
        "liga_betplay_dimayor": "colombia",
        "liga_profesional_argentina": "argentina",
        "brasileirao_serie_a": "brazil",
        # Women's competitions
        "champions_league__w_": None,
        "copa_de_la_reina__w_": "spain",
        "division_1__w_": "france",
        "bundesliga__w_": "germany",
    }

    def __init__(self, verify_coverage: bool = True) -> None:
        """
        Inicializa el enriquecedor con un servicio de Rushbet.
        
        Args:
            verify_coverage: Si True, verifica cobertura de ligas al iniciar
        """
        self.rushbet_service = RushbetService()
        self.api_client = APIClient()
        self._team_name_cache: Dict[str, str] = {}
        self._footystats_leagues_cache: Optional[List[Dict[str, Any]]] = None
        
        if verify_coverage:
            self.verify_league_coverage()

    def normalize_team_name(self, team_name: str) -> str:
        """
        Normaliza nombres de equipos para comparación.
        Primero verifica si existe un alias conocido.

        Args:
            team_name: Nombre del equipo

        Returns:
            Nombre normalizado
        """
        if team_name in self._team_name_cache:
            return self._team_name_cache[team_name]

        normalized = team_name.lower().strip()
        normalized = re.sub(r'\s+', ' ', normalized)
        normalized = re.sub(r'[^\w\s]', '', normalized)

        # Check for known aliases BEFORE other replacements
        if normalized in self.TEAM_NAME_ALIASES:
            normalized = self.TEAM_NAME_ALIASES[normalized]
            self._team_name_cache[team_name] = normalized
            return normalized

        common_replacements = {
            r'\bfc\b': '',
            r'\bcf\b': '',
            r'\bcd\b': '',
            r'\bsd\b': '',
            r'\breal\b': '',
            r'\bclub\b': '',
            r'\bdeportivo\b': '',
            r'\bathletic\b': 'atletico',
            r'\bathletico\b': 'atletico',
        }

        for pattern, new in common_replacements.items():
            normalized = re.sub(pattern, new, normalized)

        normalized = ' '.join(normalized.split())

        # Check aliases again after normalization
        if normalized in self.TEAM_NAME_ALIASES:
            normalized = self.TEAM_NAME_ALIASES[normalized]

        self._team_name_cache[team_name] = normalized
        return normalized

    def calculate_similarity(self, name1: str, name2: str) -> float:
        """
        Calcula similitud entre dos nombres de equipos.

        Args:
            name1: Primer nombre
            name2: Segundo nombre

        Returns:
            Puntuación de similitud (0-1)
        """
        norm1 = self.normalize_team_name(name1)
        norm2 = self.normalize_team_name(name2)

        ratio = SequenceMatcher(None, norm1, norm2).ratio()

        if norm1 in norm2 or norm2 in norm1:
            ratio = max(ratio, 0.85)

        words1 = set(norm1.split())
        words2 = set(norm2.split())
        if words1 and words2:
            word_overlap = len(words1 & words2) / max(len(words1), len(words2))
            ratio = max(ratio, word_overlap * 0.9)

        return ratio

    def find_best_match(
        self,
        footystats_home: str,
        footystats_away: str,
        rushbet_matches: List[RushbetMatch],
        min_similarity: float = 0.7,
    ) -> Optional[RushbetMatch]:
        """
        Encuentra el mejor partido de Rushbet que coincida con uno de FootyStats.

        Args:
            footystats_home: Equipo local de FootyStats
            footystats_away: Equipo visitante de FootyStats
            rushbet_matches: Lista de partidos de Rushbet
            min_similarity: Similitud mínima requerida

        Returns:
            Mejor partido encontrado o None
        """
        best_match = None
        best_score = 0.0

        for rb_match in rushbet_matches:
            home_sim = self.calculate_similarity(
                footystats_home, rb_match.event.home_name
            )
            away_sim = self.calculate_similarity(
                footystats_away, rb_match.event.away_name
            )

            total_score = (home_sim + away_sim) / 2

            if total_score > best_score and total_score >= min_similarity:
                best_score = total_score
                best_match = rb_match

        return best_match

    def extract_rushbet_odds_for_match(
        self, match: RushbetMatch, verbose: bool = False
    ) -> Dict[str, Optional[float]]:
        """
        Extrae todas las cuotas relevantes de un partido de Rushbet.

        Args:
            match: Partido de Rushbet
            verbose: Si True, imprime advertencias de mercados faltantes

        Returns:
            Diccionario con todas las cuotas
        """
        odds: Dict[str, Optional[float]] = {
            "o05_RB": None,
            "u05_RB": None,
            "o15_RB": None,
            "u15_RB": None,
            "o25_RB": None,
            "u25_RB": None,
            "o35_RB": None,
            "u35_RB": None,
            "o45_RB": None,
            "u45_RB": None,
            "btts_yes_RB": None,
            "btts_no_RB": None,
            "corners_o85_RB": None,
            "corners_u85_RB": None,
            "corners_o95_RB": None,
            "corners_u95_RB": None,
            "o05HT_RB": None,
            "u05HT_RB": None,
            "o05_2H_RB": None,
            "u05_2H_RB": None,
        }

        over_under_05 = match.get_over_under_odds(0.5)
        if over_under_05:
            odds["o05_RB"] = over_under_05.get("over")
            odds["u05_RB"] = over_under_05.get("under")

        over_under_15 = match.get_over_under_odds(1.5)
        if over_under_15:
            odds["o15_RB"] = over_under_15.get("over")
            odds["u15_RB"] = over_under_15.get("under")

        over_under_25 = match.get_over_under_odds(2.5)
        if over_under_25:
            odds["o25_RB"] = over_under_25.get("over")
            odds["u25_RB"] = over_under_25.get("under")

        over_under_35 = match.get_over_under_odds(3.5)
        if over_under_35:
            odds["o35_RB"] = over_under_35.get("over")
            odds["u35_RB"] = over_under_35.get("under")

        over_under_45 = match.get_over_under_odds(4.5)
        if over_under_45:
            odds["o45_RB"] = over_under_45.get("over")
            odds["u45_RB"] = over_under_45.get("under")

        btts = match.get_btts_odds()
        if btts:
            odds["btts_yes_RB"] = btts.get("yes")
            odds["btts_no_RB"] = btts.get("no")

        # Corners over/under
        corners_ou_85 = match.get_corners_over_under_odds(8.5)
        if corners_ou_85:
            odds["corners_o85_RB"] = corners_ou_85.get("over")
            odds["corners_u85_RB"] = corners_ou_85.get("under")

        corners_ou_95 = match.get_corners_over_under_odds(9.5)
        if corners_ou_95:
            odds["corners_o95_RB"] = corners_ou_95.get("over")
            odds["corners_u95_RB"] = corners_ou_95.get("under")

        # 1st Half (HT) over/under 0.5
        ht_ou_05 = match.get_over_under_1st_half_odds(0.5)
        if ht_ou_05:
            odds["o05HT_RB"] = ht_ou_05.get("over")
            odds["u05HT_RB"] = ht_ou_05.get("under")

        # 2nd Half over/under 0.5
        half2_ou_05 = match.get_over_under_2nd_half_odds(0.5)
        if half2_ou_05:
            odds["o05_2H_RB"] = half2_ou_05.get("over")
            odds["u05_2H_RB"] = half2_ou_05.get("under")

        return odds

    def get_league_term_keys_for_date(
        self, target_date: date, top_leagues_only: bool = True
    ) -> List[tuple[str, Optional[str]]]:
        """
        Obtiene las ligas más importantes para una fecha.

        Args:
            target_date: Fecha objetivo
            top_leagues_only: Si True, solo retorna las ligas principales

        Returns:
            Lista de tuplas (term_key, country_name)
        """
        if top_leagues_only:
            leagues: List[str | tuple[str, Optional[str]]] = [
                # International tournaments
                "champions_league",
                "conference_league",
                "europa_league",
                "copa_libertadores",
                "copa_sudamericana",
                "concacaf_champions_cup",
                # Cup competitions
                "copa_del_rey",
                "fa_cup",
                "efl_cup",
                "dfb_pokal",
                "coppa_italia",
                "coupe_de_france",
                "knvb_beker",
                "taca_de_portugal",
                "scottish_cup",
                "beker_van_belgie",
                "dbu_pokalen",
                "copa_argentina",
                "copa_chile",
                "copa_do_brasil",
                "turkiye_kupasi",
                # Top European leagues - Spain
                ("la_liga", "spain"),
                ("la_liga_2", "spain"),
                # England
                ("premier_league", "england"),
                ("the_championship", "england"),
                ("league_one", "england"),
                ("league_two", "england"),
                # Germany
                ("bundesliga", "germany"),
                ("2__bundesliga", "germany"),
                # Italy
                ("serie_a", "italy"),
                ("serie_b", "italy"),
                # France
                ("ligue_1", "france"),
                ("ligue_2", "france"),
                # Netherlands
                ("eredivisie", "netherlands"),
                ("eerste_divisie", "netherlands"),
                # Portugal
                ("primeira_liga", "portugal"),
                ("liga_2", "portugal"),
                ("liga_revelacao_u23", "portugal"),
                # Scotland
                ("scottish_premiership", "scotland"),
                ("championship", "scotland"),
                # Belgium
                ("jupiler_pro_league", "belgium"),
                ("challenger_pro_league", "belgium"),
                # Poland
                ("ekstraklasa", "poland"),
                # Turkey
                ("super_lig", "turkey"),
                # Denmark
                ("superligaen", "denmark"),
                # Sweden
                ("allsvenskan", "sweden"),
                # Norway
                ("eliteserien", "norway"),
                # USA
                ("mls", "usa"),
                # Australia
                ("a-league", "australia"),
                ("a-league__w_", "australia"),
                # Saudi Arabia
                ("professional_league", "saudi_arabia"),
                # Switzerland
                ("super_league", "switzerland"),
                # Greece
                ("super_league", "greece"),
                # Austria
                ("bundesliga", "austria"),
                # Russia
                ("premier_league", "russia"),
                # South America
                "liga_betplay_dimayor",
                "liga_profesional_argentina",
                "brasileirao_serie_a",
                # Women's competitions
                "champions_league__w_",
                "copa_de_la_reina__w_",
                ("division_1__w_", "france"),
                ("bundesliga__w_", "germany"),
            ]
            
            result: List[tuple[str, Optional[str]]] = []
            for league in leagues:
                if isinstance(league, tuple):
                    result.append(league)
                else:
                    result.append((league, self.LEAGUE_COUNTRY_MAP.get(league)))
            return result

        all_leagues = self.rushbet_service.get_available_leagues()
        return [(league.term_key, None) for league in all_leagues if league.event_count > 0]

    def fetch_footystats_chosen_leagues(self) -> List[Dict[str, Any]]:
        """
        Obtiene las ligas elegidas de FootyStats usando la API.
        
        Returns:
            Lista de ligas elegidas de FootyStats
        """
        if self._footystats_leagues_cache is not None:
            return self._footystats_leagues_cache
        
        try:
            response = self.api_client.get("league-list", params={"chosen_leagues_only": "true"})
            data = helper.parsing_json(response)
            
            if not data:
                print(f"⚠️  Respuesta vacía de la API de FootyStats")
                return []
            
            if "data" not in data:
                print(f"⚠️  Respuesta sin campo 'data': {list(data.keys())}")
                return []
            
            leagues = data.get("data", [])
            
            if not isinstance(leagues, list):
                print(f"⚠️  El campo 'data' no es una lista: {type(leagues)}")
                return []
            
            self._footystats_leagues_cache = leagues
            print(f"✅ {len(leagues)} ligas obtenidas de FootyStats")
            return leagues
            
        except ValueError as e:
            if "API_KEY" in str(e):
                print(f"⚠️  No se encuentra la API_KEY en el archivo .env")
                print(f"    Para habilitar verificación automática, configura API_KEY en tu archivo .env")
            else:
                print(f"⚠️  Error de validación: {e}")
            return []
        except Exception as e:
            print(f"⚠️  Error al obtener ligas de FootyStats: {type(e).__name__}: {e}")
            return []

    def get_footystats_competitive_leagues(self) -> List[Dict[str, Any]]:
        """
        Filtra solo las ligas competitivas de FootyStats (excluye youth y friendly).
        NOTA: Ahora incluye copas y competiciones femeninas que están en Rushbet.
        
        Returns:
            Lista de ligas competitivas
        """
        all_leagues = self.fetch_footystats_chosen_leagues()
        
        if not all_leagues:
            return []
        
        competitive = []
        excluded_keywords = [
            "u19", "u21", "u23", "youth", "friendly",
            "primavera", "reserves", "u18"
        ]
        
        for league in all_leagues:
            league_name = league.get("name", "").lower()
            
            if any(keyword in league_name for keyword in excluded_keywords):
                continue
            
            competitive.append(league)
        
        return competitive

    def verify_league_coverage(self) -> None:
        """
        Verifica que todas las ligas elegidas de FootyStats estén configuradas en Rushbet.
        Imprime un reporte de cobertura.
        """
        print("\n" + "=" * 80)
        print("🔍 VERIFICANDO COBERTURA DE LIGAS FOOTYSTATS EN RUSHBET")
        print("=" * 80)
        
        # Obtener ligas de FootyStats
        fs_leagues = self.get_footystats_competitive_leagues()
        if not fs_leagues:
            print("⚠️  No se pudieron obtener ligas de FootyStats")
            return
        
        # Obtener ligas configuradas en Rushbet
        configured_leagues = self.get_league_term_keys_for_date(date.today(), top_leagues_only=True)
        configured_term_keys = {term_key for term_key, _ in configured_leagues}
        
        # Mapeo de nombres de FootyStats a termKeys de Rushbet
        fs_to_rushbet_map = {
            # UEFA Competitions
            "UEFA Champions League": "champions_league",
            "Europe UEFA Champions League": "champions_league",
            "UEFA Europa League": "europa_league",
            "Europe UEFA Europa League": "europa_league",
            "UEFA Europa Conference League": "conference_league",
            "Europe UEFA Europa Conference League": "conference_league",
            # CONMEBOL
            "CONMEBOL Libertadores": "copa_libertadores",
            "CONMEBOL Sudamericana": "copa_sudamericana",
            # CONCACAF
            "CONCACAF Champions Cup": "concacaf_champions_cup",
            # Cup Competitions - Spain
            "Spain Copa Del Rey": "copa_del_rey",
            "Spain Copa del Rey": "copa_del_rey",
            "Spain Copa De La Reina": "copa_de_la_reina__w_",
            "Spain Copa de la Reina": "copa_de_la_reina__w_",
            # Cup Competitions - England
            "England FA Cup": "fa_cup",
            "England EFL Cup": "efl_cup",
            "England League Cup": "efl_cup",
            "England Carabao Cup": "efl_cup",
            # Cup Competitions - Germany
            "Germany DFB Pokal": "dfb_pokal",
            # Cup Competitions - Italy
            "Italy Coppa Italia": "coppa_italia",
            # Cup Competitions - France
            "France Coupe De France": "coupe_de_france",
            "France Coupe de France": "coupe_de_france",
            # Cup Competitions - Netherlands
            "Netherlands KNVB Beker": "knvb_beker",
            # Cup Competitions - Portugal
            "Portugal Taça De Portugal": "taca_de_portugal",
            "Portugal Taça de Portugal": "taca_de_portugal",
            "Portugal Taca de Portugal": "taca_de_portugal",
            # Cup Competitions - Scotland
            "Scotland FA Cup": "scottish_cup",
            "Scotland Scottish Cup": "scottish_cup",
            # Cup Competitions - Belgium
            "Belgium Belgian Cup": "beker_van_belgie",
            "Belgium Croky Cup": "beker_van_belgie",
            # Cup Competitions - Denmark
            "Denmark DBU Pokalen": "dbu_pokalen",
            # Cup Competitions - South America
            "Argentina Copa Argentina": "copa_argentina",
            "Chile Copa Chile": "copa_chile",
            "Brazil Copa Do Brasil": "copa_do_brasil",
            "Brazil Copa do Brasil": "copa_do_brasil",
            # Cup Competitions - Turkey
            "Turkey Turkish Cup": "turkiye_kupasi",
            "Turkey Türkiye Kupası": "turkiye_kupasi",
            "Turkey Turkiye Kupasi": "turkiye_kupasi",
            # Spain
            "Spain La Liga": "la_liga",
            "Spain Segunda Division": "la_liga_2",
            "Spain Segunda División": "la_liga_2",
            # England
            "England Premier League": "premier_league",
            "England Championship": "the_championship",
            "England League One": "league_one",
            "England League Two": "league_two",
            "England EFL League One": "league_one",
            "England EFL League Two": "league_two",
            # Germany
            "Germany Bundesliga": "bundesliga",
            "Germany Bundesliga II": "2__bundesliga",
            "Germany 2. Bundesliga": "2__bundesliga",
            # Italy
            "Italy Serie A": "serie_a",
            "Italy Serie B": "serie_b",
            # France
            "France Ligue 1": "ligue_1",
            "France Ligue 2": "ligue_2",
            # Netherlands
            "Netherlands Eredivisie": "eredivisie",
            "Netherlands Eerste Divisie": "eerste_divisie",
            # Portugal
            "Portugal Primeira Liga": "primeira_liga",
            "Portugal Liga NOS": "primeira_liga",
            "Portugal Segunda Liga": "liga_2",
            "Portugal LigaPro": "liga_2",
            "Portugal Liga Revelacao U23": "liga_revelacao_u23",
            # Scotland
            "Scotland Premiership": "scottish_premiership",
            "Scotland Championship": "championship",
            # Belgium
            "Belgium Pro League": "jupiler_pro_league",
            "Belgium Second Division": "challenger_pro_league",
            # Poland
            "Poland Ekstraklasa": "ekstraklasa",
            # Turkey
            "Turkey Super Lig": "super_lig",
            "Turkey Süper Lig": "super_lig",
            # Denmark
            "Denmark Superliga": "superligaen",
            # Sweden
            "Sweden Allsvenskan": "allsvenskan",
            # USA
            "USA Major League Soccer": "mls",
            # Australia
            "Australia A-League": "a-league",
            "Australia A-League Women": "a-league__w_",
            "Australia A-League (W)": "a-league__w_",
            # Saudi Arabia
            "Saudi Arabia Pro League": "professional_league",
            "Saudi Arabia Professional League": "professional_league",
            # Switzerland
            "Switzerland Super League": "super_league",
            # Greece
            "Greece Super League": "super_league",
            # Austria
            "Austria Bundesliga": "bundesliga",
            # Colombia
            "Colombia Primera A": "liga_betplay_dimayor",
            # Argentina
            "Argentina Liga Profesional": "liga_profesional_argentina",
            # Brazil
            "Brazil Serie A": "brasileirao_serie_a",
            # Russia
            "Russia Russian Premier League": "premier_league",
            # Norway
            "Norway Eliteserien": "eliteserien",
            # Women's competitions
            "France Feminine Division 1": "division_1__w_",
            "Germany Frauen Bundesliga": "bundesliga__w_",
            "Europe UEFA Women's Champions League": "champions_league__w_",
            "UEFA Women's Champions League": "champions_league__w_",
            # Cup competitions - additional name variants
            "Netherlands KNVB Cup": "knvb_beker",
        }
        
        covered = []
        missing = []
        
        for league in fs_leagues:
            league_name = league.get("name", "")
            rushbet_key = fs_to_rushbet_map.get(league_name)
            
            if rushbet_key and rushbet_key in configured_term_keys:
                covered.append(league_name)
            else:
                missing.append(league_name)
        
        # Imprimir reporte
        total = len(fs_leagues)
        covered_count = len(covered)
        missing_count = len(missing)
        coverage_pct = (covered_count / total * 100) if total > 0 else 0
        
        print(f"\n📊 Total de ligas FootyStats (masculinas competitivas): {total}")
        print(f"✅ Ligas cubiertas en Rushbet: {covered_count} ({coverage_pct:.1f}%)")
        print(f"❌ Ligas NO cubiertas: {missing_count}")
        
        if missing:
            print("\n⚠️  LIGAS NO CUBIERTAS EN RUSHBET:")
            for i, league in enumerate(missing, 1):
                print(f"   {i}. {league}")
        
        print("\n" + "=" * 80 + "\n")

    async def fetch_rushbet_matches_for_dates(
        self, dates: Set[date], league_keys: Optional[List[tuple[str, Optional[str]]]] = None
    ) -> Dict[date, List[RushbetMatch]]:
        """
        Obtiene partidos de Rushbet para múltiples fechas con todas las cuotas completas.

        Args:
            dates: Set de fechas
            league_keys: Lista de tuplas (term_key, country_name). None = todas las principales

        Returns:
            Diccionario de fecha -> lista de partidos con cuotas completas
        """
        if not league_keys:
            league_keys = self.get_league_term_keys_for_date(
                min(dates) if dates else date.today()
            )
        
        # Verificar cobertura de ligas antes de obtener partidos
        if self._footystats_leagues_cache is None:
            self.verify_league_coverage()

        print("Obteniendo lista de partidos de Rushbet...")
        all_matches_by_league = await self.rushbet_service.async_fetch_multiple_leagues(
            league_keys, max_concurrent=8
        )

        all_matches: List[RushbetMatch] = []
        for matches in all_matches_by_league.values():
            all_matches.extend(matches)

        if not all_matches:
            return {d: [] for d in dates}

        event_ids = {match.event.id for match in all_matches}
        print(f"Obteniendo cuotas completas para {len(event_ids)} eventos...")

        full_odds_by_event = await self.rushbet_service.async_fetch_full_odds_for_events(
            event_ids, max_concurrent=10
        )

        for match in all_matches:
            event_id = match.event.id
            if event_id in full_odds_by_event:
                match.bet_offers = full_odds_by_event[event_id]

        matches_by_date: Dict[date, List[RushbetMatch]] = {d: [] for d in dates}
        for match in all_matches:
            match_date = match.event.start.date()
            if match_date in matches_by_date:
                matches_by_date[match_date].append(match)

        return matches_by_date

    def enrich_footystats_data(
        self,
        footystats_matches: List[Dict[str, Any]],
        rushbet_matches_by_date: Dict[date, List[RushbetMatch]],
    ) -> List[Dict[str, Any]]:
        """
        Enriquece datos de FootyStats con cuotas de Rushbet.

        Args:
            footystats_matches: Lista de partidos de FootyStats (formato dict)
            rushbet_matches_by_date: Partidos de Rushbet organizados por fecha

        Returns:
            Lista de partidos enriquecidos con cuotas de Rushbet
        """
        enriched_matches = []

        for fs_match in footystats_matches:
            enriched_match = fs_match.copy()

            fs_home = fs_match.get("home_name", "")
            fs_away = fs_match.get("away_name", "")

            match_timestamp = fs_match.get("date_unix")
            if match_timestamp:
                match_dt = datetime.fromtimestamp(match_timestamp)
                match_date = match_dt.date()
            else:
                enriched_matches.append(enriched_match)
                continue

            rushbet_matches = rushbet_matches_by_date.get(match_date, [])

            if not rushbet_matches:
                enriched_matches.append(enriched_match)
                continue

            rb_match = self.find_best_match(fs_home, fs_away, rushbet_matches)

            if rb_match:
                rushbet_odds = self.extract_rushbet_odds_for_match(rb_match)
                enriched_match.update(rushbet_odds)
            else:
                default_odds = {
                    "o05_RB": None,
                    "u05_RB": None,
                    "o15_RB": None,
                    "u15_RB": None,
                    "o25_RB": None,
                    "u25_RB": None,
                    "o35_RB": None,
                    "u35_RB": None,
                    "o45_RB": None,
                    "u45_RB": None,
                    "btts_yes_RB": None,
                    "btts_no_RB": None,
                    "corners_o85_RB": None,
                    "corners_u85_RB": None,
                    "corners_o95_RB": None,
                    "corners_u95_RB": None,
                    "o05HT_RB": None,
                    "u05HT_RB": None,
                    "o05_2H_RB": None,
                    "u05_2H_RB": None,
                }
                enriched_match.update(default_odds)

            enriched_matches.append(enriched_match)

        return enriched_matches

    async def enrich_matches_async(
        self,
        footystats_matches: List[Dict[str, Any]],
        league_keys: Optional[List[tuple[str, Optional[str]]]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Enriquece partidos de FootyStats con cuotas de Rushbet de forma asíncrona.

        Args:
            footystats_matches: Lista de partidos de FootyStats
            league_keys: Lista de tuplas (term_key, country_name) (None = principales)

        Returns:
            Lista de partidos enriquecidos
        """
        dates: Set[date] = set()
        for match in footystats_matches:
            timestamp = match.get("date_unix")
            if timestamp:
                match_date = datetime.fromtimestamp(timestamp).date()
                dates.add(match_date)

        if not dates:
            print("No se encontraron fechas válidas en los partidos de FootyStats")
            return footystats_matches

        print(f"Obteniendo cuotas de Rushbet para {len(dates)} fecha(s)...")

        rushbet_matches_by_date = await self.fetch_rushbet_matches_for_dates(
            dates, league_keys
        )

        total_rb_matches = sum(len(m) for m in rushbet_matches_by_date.values())
        print(f"Total de partidos de Rushbet obtenidos: {total_rb_matches}")

        enriched = self.enrich_footystats_data(
            footystats_matches, rushbet_matches_by_date
        )

        matches_with_odds = sum(
            1 for m in enriched if m.get("o25_RB") is not None
        )
        print(f"Partidos enriquecidos con cuotas de Rushbet: {matches_with_odds}/{len(enriched)}")

        return enriched
    def debug_match_coverage(
        self,
        footystats_matches: List[Dict[str, Any]],
        rushbet_matches_by_date: Dict[date, List[RushbetMatch]],
    ) -> None:
        """
        Imprime información de debug sobre la cobertura de partidos.
        
        Args:
            footystats_matches: Partidos de FootyStats
            rushbet_matches_by_date: Partidos de Rushbet por fecha
        """
        print("\n" + "=" * 80)
        print("🔍 DEBUG: COBERTURA DE PARTIDOS RUSHBET")
        print("=" * 80)
        
        unmatched = []
        matched = []
        
        for fs_match in footystats_matches:
            fs_home = fs_match.get("home_name", "")
            fs_away = fs_match.get("away_name", "")
            fs_league = fs_match.get("competition_name", "N/A")
            
            match_timestamp = fs_match.get("date_unix")
            if not match_timestamp:
                continue
                
            match_dt = datetime.fromtimestamp(match_timestamp)
            match_date = match_dt.date()
            
            rushbet_matches = rushbet_matches_by_date.get(match_date, [])
            if not rushbet_matches:
                unmatched.append((fs_home, fs_away, fs_league, "No hay partidos de Rushbet en esa fecha"))
                continue
            
            rb_match = self.find_best_match(fs_home, fs_away, rushbet_matches)
            
            if rb_match:
                matched.append((fs_home, fs_away, fs_league))
            else:
                unmatched.append((fs_home, fs_away, fs_league, "Partido no encontrado en Rushbet"))
        
        print(f"\n✅ Partidos coincidentes: {len(matched)}/{len(footystats_matches)}")
        print(f"❌ Partidos sin coincidencia: {len(unmatched)}/{len(footystats_matches)}")
        
        if unmatched:
            print("\n⚠️  PARTIDOS SIN COBERTURA DE RUSHBET:")
            for i, (home, away, league, reason) in enumerate(unmatched, 1):
                print(f"   {i}. {home} vs {away}")
                print(f"      Liga: {league}")
                print(f"      Razón: {reason}")
        
        print("\n" + "=" * 80 + "\n")