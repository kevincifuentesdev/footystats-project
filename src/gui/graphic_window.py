"""
🦆 LudoMcPato | Wizard ÚNICO para generar tablas consolidadas (PNG)
- BTTS
- Goles FT (Over/Under)
- Córners FT
- Goles por Tiempos (1T/2T)

✅ Flujo tipo “Siguiente → Siguiente → Generar”:
1) Seleccionar CSV
2) Seleccionar carpeta de salida
3) Seleccionar mercados + filtros
4) Confirmación + Generar (con barra de progreso y logs)

- pandas, numpy, matplotlib, pillow
- Tkinter (normalmente incluido en Python de Windows)
"""

from __future__ import annotations

import math
import re
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from PIL import Image, ImageDraw, ImageFont

plt.style.use("fivethirtyeight")


TITLE_BG = "#1a5a2e"
TITLE_EDGE = "#c5a028"
TITLE_FG = "white"

HEADER_BG = "#1a472a"
HEADER_FG = "white"

ROW_BG_1 = "#2d5a3d"
ROW_BG_2 = "#1e4d2b"
ROW_TEXT = "white"

GAP_BG = "#c5a028"
GAP_TEXT = "#1a472a"

BORDER = "#C0C0C0"
FIG_BG = "#e8f5e9"


MARKET_GROUPS: Dict[str, Dict[str, dict]] = {
    "BTTS": {
        "Ambos marcan (Sí)": {
            "odds_col": "odds_btts_yes",
            "model_col": "btts_potential",
            "gap_col": "gap_btts",
            "label": "BTTS",
        },
        "Ambos marcan 1T (Sí)": {
            "odds_col": "odds_btts_1st_half_yes",
            "model_col": "btts_fhg_potential",
            "gap_col": "gap_btts_fhg",
            "label": "BTTS_1T",
        },
        "Ambos marcan 2T (Sí)": {
            "odds_col": "odds_btts_2nd_half_yes",
            "model_col": "btts_2hg_potential",
            "gap_col": "gap_btts_2hg",
            "label": "BTTS_2T",
        },
    },
    "Goles FT (Over/Under)": {
        "Más de 0.5 goles (FT)": {"odds_col": "odds_ft_over05", "model_col": "o05_potential", "gap_col": "gap_o05", "label": "O0.5_FT"},
        "Menos de 0.5 goles (FT)": {"odds_col": "odds_ft_under05", "model_col": "u05_potential", "gap_col": "gap_u05", "label": "U0.5_FT"},
        "Más de 1.5 goles (FT)": {"odds_col": "odds_ft_over15", "model_col": "o15_potential", "gap_col": "gap_o15", "label": "O1.5_FT"},
        "Menos de 1.5 goles (FT)": {"odds_col": "odds_ft_under15", "model_col": "u15_potential", "gap_col": "gap_u15", "label": "U1.5_FT"},
        "Más de 2.5 goles (FT)": {"odds_col": "odds_ft_over25", "model_col": "o25_potential", "gap_col": "gap_o25", "label": "O2.5_FT"},
        "Menos de 2.5 goles (FT)": {"odds_col": "odds_ft_under25", "model_col": "u25_potential", "gap_col": "gap_u25", "label": "U2.5_FT"},
        "Más de 3.5 goles (FT)": {"odds_col": "odds_ft_over35", "model_col": "o35_potential", "gap_col": "gap_o35", "label": "O3.5_FT"},
        "Menos de 3.5 goles (FT)": {"odds_col": "odds_ft_under35", "model_col": "u35_potential", "gap_col": "gap_u35", "label": "U3.5_FT"},
        "Más de 4.5 goles (FT)": {"odds_col": "odds_ft_over45", "model_col": "o45_potential", "gap_col": "gap_o45", "label": "O4.5_FT"},
        "Menos de 4.5 goles (FT)": {"odds_col": "odds_ft_under45", "model_col": "u45_potential", "gap_col": "gap_u45", "label": "U4.5_FT"},
    },
    "Córners FT": {
        "Más de 8.5 córners (FT)": {"odds_col": "odds_corners_over_85", "model_col": "corners_o85_potential", "gap_col": "gap_corners_o85", "label": "C_O8.5"},
        "Más de 9.5 córners (FT)": {"odds_col": "odds_corners_over_95", "model_col": "corners_o95_potential", "gap_col": "gap_corners_o95", "label": "C_O9.5"},
        "Más de 10.5 córners (FT)": {"odds_col": "odds_corners_over_105", "model_col": "corners_o105_potential", "gap_col": "gap_corners_o105", "label": "C_O10.5"},
    },
    "Goles por Tiempos": {
        "Más de 0.5 goles (1T)": {"odds_col": "odds_1st_half_over05", "model_col": "o05HT_potential", "gap_col": "gap_o05HT", "label": "O0.5_1T"},
        "Más de 1.5 goles (1T)": {"odds_col": "odds_1st_half_over15", "model_col": "o15HT_potential", "gap_col": "gap_o15HT", "label": "O1.5_1T"},
        "Más de 0.5 goles (2T)": {"odds_col": "odds_2nd_half_over05", "model_col": "o05_2H_potential", "gap_col": "gap_o05_2H", "label": "O0.5_2T"},
        "Más de 1.5 goles (2T)": {"odds_col": "odds_2nd_half_over15", "model_col": "o15_2H_potential", "gap_col": "gap_o15_2H", "label": "O1.5_2T"},
    },
}


@dataclass
class RunOptions:
    min_gap: float = 10.0
    max_gap: float = math.inf
    min_model_prob: float = 0.0
    max_rows: int = 25
    only_incomplete: bool = True
    watermark_text: str = "@LudoMcPato"
    watermark_angle: float = 25.0


def to_float(x):
    if pd.isna(x):
        return np.nan
    if isinstance(x, (int, float, np.number)):
        try:
            return float(x)
        except Exception:
            return np.nan
    if isinstance(x, str):
        s = x.replace("%", "").strip().replace(",", ".")
        if s == "":
            return np.nan
        try:
            return float(s)
        except Exception:
            return np.nan
    try:
        return float(x)
    except Exception:
        return np.nan


def safe_name(text: str) -> str:
    repl = (
        (" ", "_"),
        ("á", "a"), ("é", "e"), ("í", "i"),
        ("ó", "o"), ("ú", "u"), ("ñ", "n"),
        ("/", "-"), ("\\", "-"), (":", "-"),
        ("?", ""), ("!", ""),
    )
    for a, b in repl:
        text = text.replace(a, b)
    return text


def infer_date_str(xlsx_path: Path) -> str:
    stem = xlsx_path.stem
    parts = stem.split("_")
    if len(parts) >= 3:
        maybe = parts[-1]
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", maybe):
            return maybe
    return pd.Timestamp.now().strftime("%Y-%m-%d")


def load_matches(xlsx_path: Path) -> pd.DataFrame:
    """Load matches from an Excel (.xlsx) file."""
    df = pd.read_excel(xlsx_path, engine="openpyxl")

    if "match_date" in df.columns:
        df["match_dt"] = pd.to_datetime(
            df["match_date"],
            format="%d-%m-%Y %H:%M:%S",
            errors="coerce",
        )
        if df["match_dt"].isna().all():
            df["match_dt"] = pd.to_datetime(df["match_date"], errors="coerce")

    num_cols = set()
    model_cols = set()
    for group in MARKET_GROUPS.values():
        for cfg in group.values():
            num_cols.update([cfg["odds_col"], cfg["model_col"], cfg["gap_col"]])
            model_cols.add(cfg["model_col"])

    for col in num_cols:
        if col in df.columns:
            df[col] = df[col].apply(to_float)

    for col in model_cols:
        if col in df.columns:
            s = df[col].dropna()
            if not s.empty and s.max() <= 1.0:
                df[col] = df[col] * 100.0

    return df


def add_diagonal_watermark(image_path: Path, text: str = "@LudoMcPato", angle: float = 25.0):
    im = Image.open(image_path).convert("RGBA")
    W, H = im.size

    font_size = max(24, int(min(W, H) * 0.05))
    try:
        font = ImageFont.truetype("arial.ttf", font_size)
    except Exception:
        try:
            font = ImageFont.truetype("DejaVuSans-Bold.ttf", font_size)
        except Exception:
            font = ImageFont.load_default()

    tmp_draw = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    bbox = tmp_draw.textbbox((0, 0), text, font=font, stroke_width=2)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]

    spacing_x = int(tw * 2.5)
    spacing_y = int(th * 5.0)

    diagonal = int(math.sqrt(W**2 + H**2))
    tile_size = diagonal * 2

    tile = Image.new("RGBA", (tile_size, tile_size), (0, 0, 0, 0))
    tile_draw = ImageDraw.Draw(tile)

    alpha_fill = 50
    alpha_stroke = 30

    for y_pos in range(-tile_size, tile_size, spacing_y):
        for x_pos in range(-tile_size, tile_size, spacing_x):
            tile_draw.text(
                (x_pos, y_pos),
                text,
                font=font,
                fill=(100, 100, 100, alpha_fill),
                stroke_width=2,
                stroke_fill=(255, 255, 255, alpha_stroke),
            )

    try:
        resample = Image.Resampling.BICUBIC
    except Exception:
        resample = Image.BICUBIC  # type: ignore[attr-defined]

    tile_rotated = tile.rotate(angle, resample=resample, expand=False)

    crop_x = (tile_size - W) // 2
    crop_y = (tile_size - H) // 2
    overlay = tile_rotated.crop((crop_x, crop_y, crop_x + W, crop_y + H))

    final = Image.alpha_composite(im, overlay)
    final.convert("RGB").save(image_path, quality=95)


def _extract_hour_from_row(row: pd.Series) -> str:
    if "match_dt" in row.index and pd.notna(row["match_dt"]):
        try:
            return pd.to_datetime(row["match_dt"]).strftime("%H:%M")
        except Exception:
            pass

    if "match_date" in row.index and isinstance(row["match_date"], str) and row["match_date"].strip():
        m = re.search(r"(\d{1,2}:\d{2})", row["match_date"])
        if m:
            hhmm = m.group(1).split(":")
            return f"{int(hhmm[0]):02d}:{int(hhmm[1]):02d}"

    for k in ["kickoff_time", "match_time", "time", "hour", "start_time"]:
        if k in row.index and isinstance(row[k], str) and row[k].strip():
            m = re.search(r"(\d{1,2}:\d{2})", row[k])
            if m:
                hhmm = m.group(1).split(":")
                return f"{int(hhmm[0]):02d}:{int(hhmm[1]):02d}"

    return ""


def _text_len(s: str) -> int:
    s = "" if s is None else str(s)
    return max((len(x) for x in s.splitlines()), default=0)


def compute_column_widths(col_labels: List[str], rows: List[List[str]], pad_chars: int = 1) -> Tuple[List[float], List[int]]:
    ncols = len(col_labels)
    maxlens = []
    for c in range(ncols):
        m = _text_len(col_labels[c])
        for r in rows:
            if c < len(r):
                m = max(m, _text_len(r[c]))
        maxlens.append(m + pad_chars)

    fixed_cols = {2: 6, 3: 5, 4: 7, 5: 6, 6: 6}
    for idx, fixed_len in fixed_cols.items():
        if idx < ncols:
            maxlens[idx] = max(maxlens[idx], fixed_len)

    text_cols_len = maxlens[0] + maxlens[1] if ncols >= 2 else sum(maxlens)
    fixed_cols_len = sum(maxlens[i] for i in range(2, ncols)) if ncols > 2 else 0
    total = text_cols_len + fixed_cols_len

    if total <= 0:
        total = 1

    widths = [m / total for m in maxlens]
    return widths, maxlens


def _wrap_text(text: str, max_width: int) -> str:
    if len(text) <= max_width:
        return text
    words = text.split()
    lines = []
    current_line = []
    current_length = 0
    
    for word in words:
        if current_length + len(word) + len(current_line) <= max_width:
            current_line.append(word)
            current_length += len(word)
        else:
            if current_line:
                lines.append(' '.join(current_line))
            current_line = [word]
            current_length = len(word)
    
    if current_line:
        lines.append(' '.join(current_line))
    
    return '\n'.join(lines)


def build_table_data(sub: pd.DataFrame, gap_col: str, model_col: str, odds_col: str, platform: str = "Instagram"):
    sub = sub.dropna(subset=[gap_col]).copy()
    if sub.empty:
        return []

    sub = sub.sort_values(gap_col, ascending=False)

    if platform == "Instagram":
        league_max = 18
        match_max = 28
    else:
        league_max = 25
        match_max = 40

    rows = []
    for _, row in sub.iterrows():
        league = row["league_name"] if "league_name" in row.index else ""
        home = row.get('home_name', '')
        away = row.get('away_name', '')
        match = f"{home} vs {away}".strip()
        hour = _extract_hour_from_row(row)

        gap = to_float(row.get(gap_col, np.nan))
        model_p = to_float(row.get(model_col, np.nan))
        odds = to_float(row.get(odds_col, np.nan))

        if not (odds and odds > 0):
            continue

        house_p = 100.0 / odds

        league_wrapped = _wrap_text(str(league), league_max)
        match_wrapped = _wrap_text(str(match), match_max)

        rows.append([
            league_wrapped,
            match_wrapped,
            str(hour),
            f"{gap:.1f}" if not np.isnan(gap) else "",
            f"{model_p:.1f}%" if not np.isnan(model_p) else "",
            f"{house_p:.1f}%",
            f"{odds:.2f}",
        ])

    return rows


def _filter_incomplete(df: pd.DataFrame) -> pd.DataFrame:
    for col in ["status", "Status", "match_status", "MatchStatus"]:
        if col in df.columns:
            return df[df[col].astype(str).str.lower().str.contains("incomplete")]
    return df


def plot_table_for_market(
    df: pd.DataFrame,
    market_name: str,
    cfg: dict,
    opts: RunOptions,
    out_dir: Path,
    date_str: str,
    platform: str = "Instagram"
) -> Optional[Path]:
    gap_col, model_col, odds_col = cfg["gap_col"], cfg["model_col"], cfg["odds_col"]
    sub = df.copy()

    if gap_col not in sub.columns or model_col not in sub.columns or odds_col not in sub.columns:
        return None

    sub = sub.dropna(subset=[gap_col, odds_col, model_col])

    if math.isinf(opts.max_gap):
        sub = sub[sub[gap_col] >= opts.min_gap]
    else:
        sub = sub[(sub[gap_col] >= opts.min_gap) & (sub[gap_col] <= opts.max_gap)]

    sub = sub[sub[model_col] >= opts.min_model_prob]

    sub = sub[sub[odds_col] > 0]

    if opts.only_incomplete:
        sub = _filter_incomplete(sub)

    rows = build_table_data(sub, gap_col, model_col, odds_col, platform=platform)
    if not rows:
        return None

    if len(rows) > opts.max_rows:
        rows = rows[: opts.max_rows]

    col_labels = ["Liga", "Partido", "Hora GMT-5", "GAP", "Modelo", "Casa", "Cuota"]
    col_widths, maxlens = compute_column_widths(col_labels, rows, pad_chars=1)

    num_rows = len(rows)
    
    if platform == "Instagram":
        fig_width = 1080 / 200
        fig_height = 607 / 200
        
        if num_rows <= 8:
            font_size = 6.2
            title_size = 7.5
            row_scale = 0.92
            title_pad = 3
        elif num_rows <= 15:
            font_size = 5.5
            title_size = 6.5
            row_scale = 0.78
            title_pad = 2.5
        elif num_rows <= 20:
            font_size = 5.0
            title_size = 6.0
            row_scale = 0.68
            title_pad = 2
        elif num_rows <= 25:
            font_size = 4.6
            title_size = 5.5
            row_scale = 0.60
            title_pad = 1.5
        else:
            font_size = 4.2
            title_size = 5.0
            row_scale = 0.54
            title_pad = 1.2
    else:
        fig_width = 1600 / 200
        fig_height = 900 / 200
        
        if num_rows <= 8:
            font_size = 8.5
            title_size = 11
            row_scale = 1.2
            title_pad = 12
        elif num_rows <= 15:
            font_size = 7.5
            title_size = 9.5
            row_scale = 1.0
            title_pad = 10
        elif num_rows <= 20:
            font_size = 6.8
            title_size = 8.5
            row_scale = 0.88
            title_pad = 8
        elif num_rows <= 25:
            font_size = 6.2
            title_size = 7.8
            row_scale = 0.78
            title_pad = 6
        else:
            font_size = 5.8
            title_size = 7.2
            row_scale = 0.70
            title_pad = 5

    fig, ax = plt.subplots(figsize=(fig_width, fig_height))
    fig.patch.set_facecolor(FIG_BG)
    ax.axis("off")

    ax.set_title(
        market_name,
        fontsize=title_size,
        pad=title_pad,
        fontweight="bold",
        color=TITLE_FG,
        bbox=dict(facecolor=TITLE_BG, edgecolor=TITLE_EDGE, boxstyle="round,pad=0.2"),
        y=1.0 if platform == "Instagram" else 0.99
    )

    table = ax.table(
        cellText=rows,
        colLabels=col_labels,
        loc="center",
        cellLoc="center",
        colLoc="center",
    )

    table.auto_set_font_size(False)
    table.set_fontsize(font_size)
    table.scale(1, row_scale)

    for (row_idx, col_idx), cell in table.get_celld().items():
        if col_idx < len(col_widths):
            cell.set_width(col_widths[col_idx])

    row_line_counts = {}
    for (row_idx, col_idx), cell in table.get_celld().items():
        if row_idx > 0:
            cell_text = cell.get_text().get_text()
            line_count = cell_text.count('\n') + 1
            row_line_counts[row_idx] = max(row_line_counts.get(row_idx, 1), line_count)

    for (row_idx, col_idx), cell in table.get_celld().items():
        txt = cell.get_text()
        cell.set_edgecolor(BORDER)

        if row_idx == 0:
            cell.set_facecolor(HEADER_BG)
            cell.set_linewidth(1.4)
            txt.set_color(HEADER_FG)
            txt.set_weight("bold")  # type: ignore[attr-defined]
            txt.set_ha("center")  # type: ignore[attr-defined]
            txt.set_fontsize(font_size * 1.1)
        else:
            cell.set_linewidth(0.8)
            cell.set_facecolor(ROW_BG_1 if row_idx % 2 == 0 else ROW_BG_2)
            txt.set_color(ROW_TEXT)

            if col_idx in (0, 1):
                txt.set_ha("left")  # type: ignore[attr-defined]
                txt.set_va("center")  # type: ignore[attr-defined]
                txt.set_wrap(True)
            else:
                txt.set_ha("center")  # type: ignore[attr-defined]
                txt.set_va("center")  # type: ignore[attr-defined]

            if col_idx == 3:
                cell.set_facecolor(GAP_BG)
                txt.set_color(GAP_TEXT)
                txt.set_weight("bold")  # type: ignore[attr-defined]
            
            if row_idx in row_line_counts:
                lines = row_line_counts[row_idx]
                if lines > 1:
                    current_height = cell.get_height()
                    cell.set_height(current_height * lines * 0.85)

    fig.tight_layout(pad=0.8)

    safe_market = safe_name(market_name)
    platform_dir = out_dir / platform
    platform_dir.mkdir(parents=True, exist_ok=True)
    out_path = platform_dir / f"{date_str}_{safe_market}_TABLA_CONSOLIDADA.png"
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor=FIG_BG)
    plt.close(fig)

    add_diagonal_watermark(out_path, text=opts.watermark_text, angle=opts.watermark_angle)
    return out_path


def count_candidates_for_market(df: pd.DataFrame, cfg: dict, opts: RunOptions) -> Tuple[Optional[int], List[str]]:
    gap_col, model_col, odds_col = cfg["gap_col"], cfg["model_col"], cfg["odds_col"]
    missing = [c for c in (gap_col, model_col, odds_col) if c not in df.columns]
    if missing:
        return None, missing

    sub = df.dropna(subset=[gap_col, odds_col, model_col]).copy()

    if math.isinf(opts.max_gap):
        sub = sub[sub[gap_col] >= opts.min_gap]
    else:
        sub = sub[(sub[gap_col] >= opts.min_gap) & (sub[gap_col] <= opts.max_gap)]

    sub = sub[sub[model_col] >= opts.min_model_prob]

    sub = sub[sub[odds_col] > 0]

    if opts.only_incomplete:
        sub = _filter_incomplete(sub)

    return int(len(sub)), []


def _tk_available() -> bool:
    try:
        import tkinter
        return True
    except Exception:
        return False


@dataclass
class UiResult:
    csv_path: Path
    out_dir: Path
    selected: Dict[str, List[str]]
    options: RunOptions


def run_wizard(parent=None) -> Optional[UiResult]:
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox

    state = {
        "xlsx_path": None,
        "out_dir": None,
        "selected": {},
        "options": RunOptions(),
        "df_cache": None,
        "df_cache_path": None,
        "preview_token": 0,
        "preview_ready": False,
    }

    if parent:
        root = tk.Toplevel(parent)
        root.transient(parent)
    else:
        root = tk.Tk()
    
    root.title("🦆 LudoMcPato | Wizard de Gráficos (Tablas Consolidadas)")

    screen_w = root.winfo_screenwidth()
    screen_h = root.winfo_screenheight()
    # Use nearly full screen but leave room for taskbar
    win_w = int(screen_w * 0.95)
    win_h = int(screen_h * 0.9)
    pos_x = (screen_w - win_w) // 2
    pos_y = 0
    root.geometry(f"{win_w}x{win_h}+{pos_x}+{pos_y}")
    root.minsize(800, 500)

    style = ttk.Style()
    try:
        style.theme_use("clam")
    except Exception:
        pass

    outer = ttk.Frame(root, padding=16)
    outer.pack(fill="both", expand=True)

    hdr = ttk.Frame(outer)
    hdr.pack(fill="x", pady=(0, 12))

    title = ttk.Label(
        hdr,
        text="🦆 LudoMcPato | Generador de Gráficos (Wizard)",
        font=("Segoe UI", 18, "bold"),
    )
    title.pack(anchor="w")

    subtitle = ttk.Label(
        hdr,
        text="Sigue los pasos: 1) CSV  →  2) Carpeta  →  3) Mercados & Filtros  →  4) Confirmar & Generar",
        font=("Segoe UI", 11),
    )
    subtitle.pack(anchor="w", pady=(4, 0))

    content = ttk.Frame(outer)
    content.pack(fill="both", expand=True)

    footer = ttk.Frame(outer)
    footer.pack(fill="x", pady=(12, 0))

    step_label = ttk.Label(footer, text="", font=("Segoe UI", 11, "bold"))
    step_label.pack(side="left")

    btn_back = ttk.Button(footer, text="⬅ Atrás")
    btn_next = ttk.Button(footer, text="Siguiente ➡")
    btn_cancel = ttk.Button(footer, text="Cancelar")
    btn_cancel.pack(side="right")
    btn_next.pack(side="right", padx=(8, 0))
    btn_back.pack(side="right", padx=(8, 0))

    frames: List[ttk.Frame] = []
    current_idx = {"i": 0}

    def show_step(i: int):
        current_idx["i"] = i
        for j, fr in enumerate(frames):
            fr.pack_forget()
            if j == i:
                fr.pack(fill="both", expand=True)

        step_label.configure(text=f"Paso {i+1} de {len(frames)}")
        btn_back.configure(state=("disabled" if i == 0 else "normal"))
        if i == len(frames) - 1:
            btn_next.configure(text="✅ Generar", state="disabled")
            state["preview_ready"] = False
            refresh_summary()
        else:
            btn_next.configure(text="Siguiente ➡", state="normal")

    f1 = ttk.Frame(content, padding=12)
    frames.append(f1)

    ttk.Label(f1, text="1) Selecciona el archivo Excel de entrada", font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(0, 8))
    ttk.Label(
        f1,
        text="Tip: normalmente se llama matches_custom_YYYY-MM-DD.xlsx\n"
             "Debe contener league_name, home_name, away_name, match_date y las columnas odds/model/gap de tus mercados.",
        font=("Segoe UI", 11),
    ).pack(anchor="w", pady=(0, 10))

    ttk.Label(f1, text="Archivo seleccionado:", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(8, 4))
    
    lbl_xlsx = ttk.Entry(f1, state='readonly', font=("Segoe UI", 10))
    lbl_xlsx.pack(fill="x", pady=(0, 10))

    def update_xlsx_display(path_str: str):
        lbl_xlsx.configure(state='normal')
        lbl_xlsx.delete(0, tk.END)
        lbl_xlsx.insert(0, path_str)
        lbl_xlsx.configure(state='readonly')
        root.update_idletasks()

    update_xlsx_display("(aún no seleccionado)")

    def pick_xlsx():
        p = filedialog.askopenfilename(
            parent=root,
            title="Selecciona tu Excel (matches_custom_*.xlsx)",
            filetypes=[("Excel", "*.xlsx"), ("Todos", "*.*")],
            initialdir="~"
        )
        root.lift()
        root.focus_force()
        if p:
            state["xlsx_path"] = Path(p)
            update_xlsx_display(str(state["xlsx_path"]))

    def use_latest_xlsx():
        candidates = sorted(Path.cwd().glob("matches_custom_*.xlsx"), key=lambda p: p.stat().st_mtime, reverse=True)
        if not candidates:
            messagebox.showerror("No encontrado", "No encontré matches_custom_*.xlsx en la carpeta actual.", parent=root)
            return
        state["xlsx_path"] = candidates[0]
        update_xlsx_display(str(state["xlsx_path"]))

    btns = ttk.Frame(f1)
    btns.pack(anchor="w", pady=(10, 0))

    ttk.Button(btns, text="📄 Elegir Excel…", command=pick_xlsx).pack(side="left", padx=(0, 8))
    ttk.Button(btns, text="🕒 Usar el más reciente (carpeta actual)", command=use_latest_xlsx).pack(side="left")

    f2 = ttk.Frame(content, padding=12)
    frames.append(f2)

    ttk.Label(f2, text="2) Selecciona la carpeta de salida", font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(0, 8))
    ttk.Label(
        f2,
        text="Aquí se guardarán subcarpetas por grupo (BTTS, Goles FT, etc.) y dentro los PNG con watermark.",
        font=("Segoe UI", 11),
    ).pack(anchor="w", pady=(0, 10))

    ttk.Label(f2, text="Carpeta seleccionada:", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(8, 4))
    lbl_out = ttk.Entry(f2, state='readonly', font=("Segoe UI", 10))
    lbl_out.pack(fill="x", pady=(0, 10))

    def update_out_display(path_str: str):
        lbl_out.configure(state='normal')
        lbl_out.delete(0, tk.END)
        lbl_out.insert(0, path_str)
        lbl_out.configure(state='readonly')
        root.update_idletasks()

    update_out_display("(aún no seleccionada)")

    def pick_out():
        p = filedialog.askdirectory(
            parent=root,
            title="Selecciona carpeta de salida",
            initialdir="~"
        )
        root.lift()
        root.focus_force()
        if p:
            state["out_dir"] = Path(p)
            update_out_display(str(state["out_dir"]))

    def use_default_out():
        state["out_dir"] = Path.cwd() / "tablas_consolidadas"
        update_out_display(str(state["out_dir"]))

    btns2 = ttk.Frame(f2)
    btns2.pack(anchor="w", pady=(10, 0))
    ttk.Button(btns2, text="📁 Elegir carpeta…", command=pick_out).pack(side="left", padx=(0, 8))
    ttk.Button(btns2, text="⭐ Usar carpeta por defecto (tablas_consolidadas)", command=use_default_out).pack(side="left")

    f3 = ttk.Frame(content, padding=12)
    frames.append(f3)

    ttk.Label(f3, text="3) Selecciona mercados y filtros", font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(0, 8))

    filt = ttk.LabelFrame(f3, text="Filtros (aplican a TODOS los mercados)", padding=12)
    filt.pack(fill="x", pady=(0, 10))

    def _lbl(parent, text):
        return ttk.Label(parent, text=text, font=("Segoe UI", 10, "bold"))

    e_min_gap = ttk.Entry(filt, width=10)
    e_max_gap = ttk.Entry(filt, width=10)
    e_min_prob = ttk.Entry(filt, width=10)
    e_max_rows = ttk.Entry(filt, width=10)

    e_min_gap.insert(0, "10")
    e_max_gap.insert(0, "")
    e_min_prob.insert(0, "0")
    e_max_rows.insert(0, "25")

    v_incomplete = tk.BooleanVar(value=True)

    _lbl(filt, "GAP mínimo").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=4)
    e_min_gap.grid(row=0, column=1, sticky="w", pady=4)

    _lbl(filt, "GAP máximo (vacío = ∞)").grid(row=0, column=2, sticky="w", padx=(18, 8), pady=4)
    e_max_gap.grid(row=0, column=3, sticky="w", pady=4)

    _lbl(filt, "Prob. mínima modelo (0-100)").grid(row=0, column=4, sticky="w", padx=(18, 8), pady=4)
    e_min_prob.grid(row=0, column=5, sticky="w", pady=4)

    _lbl(filt, "Máx. filas (Top N por GAP)").grid(row=0, column=6, sticky="w", padx=(18, 8), pady=4)
    e_max_rows.grid(row=0, column=7, sticky="w", pady=4)

    ttk.Checkbutton(
        filt,
        text="Solo partidos INCOMPLETE (recomendado)",
        variable=v_incomplete
    ).grid(row=1, column=0, columnspan=8, sticky="w", pady=(8, 0))

    nb = ttk.Notebook(f3)
    nb.pack(fill="both", expand=True)

    default_checked_markets = {
        "Más de 2.5 goles (FT)",
        "Menos de 2.5 goles (FT)",
        "Más de 1.5 goles (FT)",
        "Menos de 3.5 goles (FT)",
        "Ambos marcan (Sí)",
        "Más de 0.5 goles (1T)",
        "Más de 0.5 goles (2T)",
        "Más de 8.5 córners (FT)",
        "Más de 9.5 córners (FT)",
    }

    group_vars: Dict[str, List[Tuple[str, tk.BooleanVar]]] = {}

    for group_name, markets in MARKET_GROUPS.items():
        tab = ttk.Frame(nb, padding=10)
        nb.add(tab, text=group_name)

        canvas = tk.Canvas(tab, borderwidth=0, highlightthickness=0)
        scroll = ttk.Scrollbar(tab, orient="vertical", command=canvas.yview)
        inner = ttk.Frame(canvas)

        inner.bind("<Configure>", lambda e, c=canvas: c.configure(scrollregion=c.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=scroll.set)

        canvas.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        vars_list: List[Tuple[str, tk.BooleanVar]] = []
        for mname in markets.keys():
            v = tk.BooleanVar(value=mname in default_checked_markets)
            ttk.Checkbutton(inner, text=mname, variable=v).pack(anchor="w", pady=4)
            vars_list.append((mname, v))

        group_vars[group_name] = vars_list

        btns_tab = ttk.Frame(inner, padding=(0, 10, 0, 0))
        btns_tab.pack(fill="x")

        def _select_all(g=group_name):
            for _, v in group_vars[g]:
                v.set(True)

        def _select_none(g=group_name):
            for _, v in group_vars[g]:
                v.set(False)

        ttk.Button(btns_tab, text="Todos", command=_select_all).pack(side="left", padx=6)
        ttk.Button(btns_tab, text="Ninguno", command=_select_none).pack(side="left", padx=6)

    global_btns = ttk.Frame(f3, padding=(0, 10, 0, 0))
    global_btns.pack(fill="x")

    def global_all():
        for g in group_vars:
            for _, v in group_vars[g]:
                v.set(True)
        root.update_idletasks()

    def global_none():
        for g in group_vars:
            for _, v in group_vars[g]:
                v.set(False)
        root.update_idletasks()

    ttk.Button(global_btns, text="Seleccionar TODO", command=global_all).pack(side="left", padx=6)
    ttk.Button(global_btns, text="DESELECCIONAR TODO", command=global_none).pack(side="left", padx=6)

    f4 = ttk.Frame(content, padding=0)
    frames.append(f4)

    f4_canvas = tk.Canvas(f4, borderwidth=0, highlightthickness=0)
    f4_scroll = ttk.Scrollbar(f4, orient="vertical", command=f4_canvas.yview)
    f4_inner = ttk.Frame(f4_canvas, padding=12)

    f4_inner.bind("<Configure>", lambda e: f4_canvas.configure(scrollregion=f4_canvas.bbox("all")))
    f4_canvas.create_window((0, 0), window=f4_inner, anchor="nw")
    f4_canvas.configure(yscrollcommand=f4_scroll.set)

    f4_canvas.pack(side="left", fill="both", expand=True)
    f4_scroll.pack(side="right", fill="y")

    def _on_f4_mousewheel(event):
        f4_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _on_f4_mousewheel_linux(event):
        if event.num == 4:
            f4_canvas.yview_scroll(-1, "units")
        elif event.num == 5:
            f4_canvas.yview_scroll(1, "units")

    f4_canvas.bind("<MouseWheel>", _on_f4_mousewheel)
    f4_canvas.bind("<Button-4>", _on_f4_mousewheel_linux)
    f4_canvas.bind("<Button-5>", _on_f4_mousewheel_linux)

    ttk.Label(f4_inner, text="4) Confirmar y generar", font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(0, 8))
    ttk.Label(f4_inner, text='Revisa el resumen. Si todo esta bien, dale a "Generar".', font=("Segoe UI", 11)).pack(anchor="w", pady=(0, 10))

    summary_box = tk.Text(f4_inner, height=8, wrap="word")
    summary_box.pack(fill="x", pady=(0, 10))

    summary_box.configure(state="disabled")

    preview_frame = ttk.LabelFrame(f4_inner, text="🔎 Preview: cuántos picks pasan filtros", padding=10)
    preview_frame.pack(fill="x", pady=(0, 10))

    preview_status_var = tk.StringVar(value="(aún no calculado)")
    ttk.Label(preview_frame, textvariable=preview_status_var, font=("Segoe UI", 10)).pack(anchor="w", pady=(0, 6))

    cols = ("Grupo", "Mercado", "Candidatos", "Salen (Top N)", "Notas")
    preview_tree = ttk.Treeview(preview_frame, columns=cols, show="headings", height=5)
    for c in cols:
        preview_tree.heading(c, text=c)
    preview_tree.column("Grupo", width=120, anchor="w")
    preview_tree.column("Mercado", width=280, anchor="w")
    preview_tree.column("Candidatos", width=80, anchor="center")
    preview_tree.column("Salen (Top N)", width=80, anchor="center")
    preview_tree.column("Notas", width=180, anchor="w")

    tree_scroll = ttk.Scrollbar(preview_frame, orient="vertical", command=preview_tree.yview)
    preview_tree.configure(yscrollcommand=tree_scroll.set)

    tree_wrap = ttk.Frame(preview_frame)
    tree_wrap.pack(fill="x", expand=False)
    preview_tree.pack(in_=tree_wrap, side="left", fill="x", expand=True)
    tree_scroll.pack(in_=tree_wrap, side="right", fill="y")

    btn_preview_row = ttk.Frame(preview_frame)
    btn_preview_row.pack(fill="x", pady=(8, 0))

    btn_recalc_preview = ttk.Button(btn_preview_row, text="🔄 Recalcular preview")
    btn_recalc_preview.pack(side="left")

    def _preview_clear():
        for it in preview_tree.get_children():
            preview_tree.delete(it)

    prog = ttk.Progressbar(f4_inner, mode="determinate")
    prog.pack(fill="x", pady=(6, 8))

    log = tk.Text(f4_inner, height=8, wrap="word")
    log.pack(fill="x", pady=(0, 10))
    log.configure(state="disabled")

    def log_write(msg: str):
        log.configure(state="normal")
        log.insert("end", msg + "\n")
        log.see("end")
        log.configure(state="disabled")

    def refresh_summary():
        opts = RunOptions()

        def _f(entry, default):
            try:
                return float((entry.get() or str(default)).strip())
            except Exception:
                return default

        def _i(entry, default):
            try:
                return int(float((entry.get() or str(default)).strip()))
            except Exception:
                return default

        opts.min_gap = _f(e_min_gap, 10.0)
        max_gap_raw = (e_max_gap.get() or "").strip()
        opts.max_gap = math.inf if max_gap_raw == "" else (_f(e_max_gap, math.inf))
        opts.min_model_prob = _f(e_min_prob, 0.0)
        opts.max_rows = _i(e_max_rows, 25)
        opts.only_incomplete = bool(v_incomplete.get())

        selected: Dict[str, List[str]] = {}
        total = 0
        for g, pairs in group_vars.items():
            sel = [name for name, v in pairs if v.get()]
            if sel:
                selected[g] = sel
                total += len(sel)

        if not selected:
            selected = {g: list(markets.keys()) for g, markets in MARKET_GROUPS.items()}
            total = sum(len(v) for v in selected.values())

        state["selected"] = selected
        state["options"] = opts

        xlsxp = state["xlsx_path"]
        outp = state["out_dir"]
        xlsx_line = str(xlsxp) if xlsxp else "(NO seleccionado)"
        out_line = str(outp) if outp else "(NO seleccionado)"

        lines = []
        lines.append("📌 RESUMEN")
        lines.append("")
        lines.append(f"📄 Excel: {xlsx_line}")
        lines.append(f"📁 Salida: {out_line}")
        lines.append("")
        lines.append("🎛️ Filtros:")
        lines.append(f"  - GAP: {opts.min_gap} a {'∞' if math.isinf(opts.max_gap) else opts.max_gap}")
        lines.append(f"  - Prob. modelo mínima: {opts.min_model_prob}")
        lines.append(f"  - Top N por mercado: {opts.max_rows}")
        lines.append(f"  - Solo INCOMPLETE: {'Sí' if opts.only_incomplete else 'No'}")
        lines.append("")
        lines.append(f"✅ Mercados seleccionados: {total}")
        for g in selected:
            lines.append(f"  • {g}: {len(selected[g])}")

        summary_box.configure(state="normal")
        summary_box.delete("1.0", "end")
        summary_box.insert("end", "\n".join(lines))
        summary_box.configure(state="disabled")

        start_preview_count()

    

    btn_recalc_preview.configure(command=refresh_summary)

    def start_preview_count():
        xlsx_path = state.get("xlsx_path")
        if xlsx_path is None:
            preview_status_var.set("⚠️  No hay archivo Excel seleccionado.")
            btn_next.configure(state="normal")
            state["preview_ready"] = True
            return

        state["preview_token"] = int(state.get("preview_token", 0)) + 1
        token = state["preview_token"]
        state["preview_ready"] = False

        preview_status_var.set("⏳ Calculando preview…")
        _preview_clear()
        btn_next.configure(state="disabled")

        def worker():
            try:
                df = state.get("df_cache")
                if df is None or state.get("df_cache_path") != xlsx_path:
                    df = load_matches(xlsx_path)
                    state["df_cache"] = df
                    state["df_cache_path"] = xlsx_path

                opts: RunOptions = state["options"]
                selected: Dict[str, List[str]] = state["selected"]

                rows = []
                total_candidates = 0
                total_outputs = 0
                total_missing = 0

                for group_name, market_names in selected.items():
                    for market_name in market_names:
                        cfg = MARKET_GROUPS[group_name][market_name]
                        cnt, missing = count_candidates_for_market(df, cfg, opts)
                        if cnt is None:
                            total_missing += 1
                            rows.append((group_name, market_name, "—", "—", f"Faltan columnas: {', '.join(missing)}"))
                        else:
                            out_n = min(int(cnt), int(opts.max_rows))
                            total_candidates += int(cnt)
                            total_outputs += int(out_n)
                            rows.append((group_name, market_name, str(cnt), str(out_n), ""))

                def _key(r):
                    try:
                        c = int(r[2]) if r[2].isdigit() else -1
                    except Exception:
                        c = -1
                    return (r[0], -c, r[1])

                rows = sorted(rows, key=_key)

                def apply():
                    if state.get("preview_token") != token:
                        return

                    _preview_clear()
                    for r in rows:
                        preview_tree.insert("", "end", values=r)

                    preview_status_var.set(
                        f"✅ Preview listo | Candidatos: {total_candidates} | "
                        f"Salen (Top N): {total_outputs} | "
                        f"Mercados con columnas faltantes: {total_missing}"
                    )
                    state["preview_ready"] = True
                    btn_next.configure(state="normal")

                root.after(0, apply)

            except Exception as e:
                def apply_err():
                    if state.get("preview_token") != token:
                        return
                    preview_status_var.set(f"❌ Error calculando preview: {e}")
                    state["preview_ready"] = True
                    btn_next.configure(state="normal")

                root.after(0, apply_err)

        threading.Thread(target=worker, daemon=True).start()


    def validate_step(i: int) -> bool:
        if i == 0:
            if state["xlsx_path"] is None:
                messagebox.showwarning("Falta Excel", "Selecciona el archivo Excel para continuar.")
                return False
        if i == 1:
            if state["out_dir"] is None:
                state["out_dir"] = Path.cwd() / "tablas_consolidadas"
                update_out_display(str(state["out_dir"]))
        if i == 2:
            pass
        return True

    def on_back():
        i = current_idx["i"]
        if i > 0:
            show_step(i - 1)

    def on_next():
        i = current_idx["i"]

        if i == len(frames) - 1:
            if not state["xlsx_path"]:
                messagebox.showerror("Excel faltante", "No hay archivo Excel seleccionado.")
                show_step(0)
                return
            if not state["out_dir"]:
                state["out_dir"] = Path.cwd() / "tablas_consolidadas"
                update_out_display(str(state["out_dir"]))

            start_generation()
            return

        if not validate_step(i):
            return

        show_step(i + 1)

    def on_cancel():
        if messagebox.askyesno("Cancelar", "¿Seguro que quieres salir?"):
            root.destroy()

    btn_back.configure(command=on_back)
    btn_next.configure(command=on_next)
    btn_cancel.configure(command=on_cancel)

    def start_generation():
        btn_back.configure(state="disabled")
        btn_next.configure(state="disabled")
        btn_cancel.configure(state="disabled")

        log_write("🚀 Iniciando generación…")
        prog["value"] = 0
        prog["maximum"] = 1

        def worker():
            try:
                xlsx_path = state["xlsx_path"]
                out_dir = state["out_dir"]
                opts: RunOptions = state["options"]
                selected: Dict[str, List[str]] = state["selected"]

                if xlsx_path is None or out_dir is None:
                    raise RuntimeError("Faltan rutas (Excel o salida).")

                out_dir.mkdir(parents=True, exist_ok=True)

                df = state.get("df_cache") if state.get("df_cache_path") == xlsx_path else None
                if df is None:
                    log_write(f"📄 Cargando Excel (una sola vez): {xlsx_path.name}")
                    df = load_matches(xlsx_path)
                    state["df_cache"] = df
                    state["df_cache_path"] = xlsx_path
                else:
                    log_write(f"📄 Usando Excel en memoria (cache): {xlsx_path.name}")
                date_str = infer_date_str(xlsx_path)

                parent_dir = out_dir / f"graficos_partidos_{date_str}"
                parent_dir.mkdir(parents=True, exist_ok=True)

                total_tasks = sum(len(v) for v in selected.values())
                if total_tasks <= 0:
                    total_tasks = 1

                prog["maximum"] = total_tasks
                done = 0

                for group_name, market_names in selected.items():
                    group_dir = parent_dir / safe_name(group_name)
                    group_dir.mkdir(parents=True, exist_ok=True)

                    for market_name in market_names:
                        cfg = MARKET_GROUPS[group_name][market_name]
                        
                        out_ig = plot_table_for_market(df, market_name, cfg, opts, group_dir, date_str, platform="Instagram")
                        
                        out_x = plot_table_for_market(df, market_name, cfg, opts, group_dir, date_str, platform="X")

                        done += 1
                        prog["value"] = done

                        if out_ig is None and out_x is None:
                            log_write(f"⚠️  {market_name}: sin datos o columnas faltantes (omitido).")
                        else:
                            status_parts = []
                            if out_ig:
                                status_parts.append(f"Instagram: {out_ig.name}")
                            if out_x:
                                status_parts.append(f"X: {out_x.name}")
                            log_write(f"✅ {market_name}: {' | '.join(status_parts)}")

                log_write("")
                log_write(f"🎉 Listo. Carpeta final: {parent_dir}")
                log_write("Tip: si ves muchos ⚠️, revisa que el Excel tenga las columnas del mercado.")

            except Exception as e:
                log_write(f"❌ Error: {e}")
            finally:
                btn_cancel.configure(state="normal")
                btn_next.configure(state="normal", text="Finalizar")
                btn_next.configure(command=root.destroy)

        t = threading.Thread(target=worker, daemon=True)
        t.start()

    state["out_dir"] = Path.cwd() / "tablas_consolidadas"
    update_out_display(str(state["out_dir"]))

    show_step(0)
    root.mainloop()

    if state["xlsx_path"] and state["out_dir"]:
        return UiResult(
            csv_path=state["xlsx_path"],
            out_dir=state["out_dir"],
            selected=state["selected"] if state["selected"] else {g: list(m.keys()) for g, m in MARKET_GROUPS.items()},
            options=state["options"],
        )
    return None


def _latest_matches_xlsx() -> Path:
    candidates = sorted(Path.cwd().glob("matches_custom_*.xlsx"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not candidates:
        raise FileNotFoundError("No encontré archivos matches_custom_*.xlsx en la carpeta actual.")
    return candidates[0]


def main_cli():
    print("\n🦆 LudoMcPato | Modo consola (fallback)\n")

    try:
        xlsx_path = _latest_matches_xlsx()
        print(f"[INFO] Usando Excel más reciente: {xlsx_path.name}")
    except Exception as e:
        raise SystemExit(f"[ERROR] {e}")

    out_dir = Path.cwd() / "tablas_consolidadas"
    out_dir.mkdir(parents=True, exist_ok=True)

    opts = RunOptions()
    try:
        opts.min_gap = float(input("GAP mínimo (default 10): ").strip() or "10")
    except Exception:
        opts.min_gap = 10.0

    max_gap_raw = input("GAP máximo (Enter para ∞): ").strip()
    if max_gap_raw == "":
        opts.max_gap = math.inf
    else:
        try:
            opts.max_gap = float(max_gap_raw)
        except Exception:
            opts.max_gap = math.inf

    try:
        opts.min_model_prob = float(input("Prob. mínima del modelo (0-100) (default 0): ").strip() or "0")
    except Exception:
        opts.min_model_prob = 0.0

    try:
        opts.max_rows = int(float(input("Máx. filas (Top N) (default 25): ").strip() or "25"))
    except Exception:
        opts.max_rows = 25

    only_incomplete_raw = (input("Solo INCOMPLETE? (Y/n): ").strip() or "Y").lower()
    opts.only_incomplete = (only_incomplete_raw != "n")

    selected = {g: list(markets.keys()) for g, markets in MARKET_GROUPS.items()}

    print("[INFO] Cargando Excel…")
    df = load_matches(xlsx_path)
    date_str = infer_date_str(xlsx_path)

    parent_dir = out_dir / f"graficos_partidos_{date_str}"
    parent_dir.mkdir(parents=True, exist_ok=True)

    for group_name, market_names in selected.items():
        group_dir = parent_dir / safe_name(group_name)
        group_dir.mkdir(parents=True, exist_ok=True)
        for market_name in market_names:
            cfg = MARKET_GROUPS[group_name][market_name]
            
            out_ig = plot_table_for_market(df, market_name, cfg, opts, group_dir, date_str, platform="Instagram")
            out_x = plot_table_for_market(df, market_name, cfg, opts, group_dir, date_str, platform="X")
            
            if out_ig or out_x:
                status = []
                if out_ig:
                    status.append(f"Instagram: {out_ig.name}")
                if out_x:
                    status.append(f"X: {out_x.name}")
                print(f"[OK] {market_name}: {' | '.join(status)}")
            else:
                print(f"[WARN] {market_name}: omitido (sin datos/columnas)")

    print(f"\n✅ LISTO. Gráficos generados en: {parent_dir}\n")


def main():
    if _tk_available():
        run_wizard()
    else:
        main_cli()


if __name__ == "__main__":
    main()
