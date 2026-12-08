"""
When is the game really over?  Analysis pipeline.

Reads the official 2027 BTAA Love Data Week NCAA Women's Basketball Data Set
(play_by_play.parquet, games.parquet) and writes the data behind every chart
to site/data.json.

Usage:
    python analysis/pipeline.py --data /path/to/btaa_files --season 2026

Definitions
-----------
decided      : the last game-clock minute at which the eventual loser's ESPN win
               probability was >= 10%. 0 if it never was ("decided before tip-off").
toss-up min  : game-clock minutes, weighted by time between plays, during which the
               eventual winner's win probability was between 25% and 75%.
"""
import argparse, json
from pathlib import Path
import duckdb
import numpy as np
import pandas as pd

BIG_TEN_ID = "7"
TV_CHANNELS = {"BTN", "ESPN", "ESPN2", "ESPNU", "ESPNEWS", "FS1", "FOX", "ABC", "NBC",
               "CBS/Paramount+", "truTV", "SEC Network", "ACC Network", "ION", "ABC/ESPN", "NBC/Peacock"}


def game_clock(per, mins, secs):
    """Elapsed game minutes: four 10-minute quarters, then 5-minute overtimes."""
    left = mins * 60 + secs
    return np.where(per <= 4, (per - 1) * 10 + (600 - left) / 60, 40 + (per - 5) * 5 + (300 - left) / 60)


def game_metrics(g, decided_at=0.10, band=(0.25, 0.75)):
    """Return decision minute, toss-up minutes and a 0.5-minute trace for one game."""
    home_won = g.home_score.iat[-1] > g.away_score.iat[-1]
    w = g.wp.values if home_won else 1 - g.wp.values           # winner's win probability
    t = np.clip(g.t.values, 0, None)
    end = max(40.0, t.max())
    alive = w < 1 - decided_at
    lock = float(t[alive].max()) if alive.any() else 0.0
    dt = np.clip(np.diff(np.append(t, end)), 0, None)
    toss = float(dt[(w >= band[0]) & (w <= band[1])].sum())
    grid = np.arange(0, end + 0.01, 0.5)
    idx = np.clip(np.searchsorted(t, grid, side="right") - 1, 0, len(w) - 1)
    trace = np.round(w[idx] * 100).astype(int)
    trace[0] = round(w[0] * 100)
    return dict(home_won=bool(home_won), lock=round(lock, 2), toss=round(toss, 2), end=round(end, 1),
                pre=round(float(w[0]), 3), trace=trace.tolist())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, help="folder with the official BTAA parquet files")
    ap.add_argument("--season", type=int, default=2026)
    ap.add_argument("--out", default="site/data.json")
    a = ap.parse_args()
    D, con = Path(a.data), duckdb.connect()

    games = con.sql(f"""select id::bigint game_id, home_id::int h, away_id::int a,
            home_conference_id::varchar hc, away_conference_id::varchar ac, broadcast, status_type_completed done
            from '{D/'games.parquet'}' where season={a.season}""").df()
    big10 = set(games.loc[games.hc == BIG_TEN_ID, "h"]) | set(games.loc[games.ac == BIG_TEN_ID, "a"])

    pbp = con.sql(f"""select game_id::bigint game_id, game_play_number n, period_number per,
            clock_minutes mins, clock_seconds secs, espn_home_wp wp, home_score, away_score,
            home_team_id::int h, away_team_id::int a, home_team_name hn, away_team_name an
            from '{D/'play_by_play.parquet'}'
            where season={a.season} and espn_home_wp is not null order by game_id, n""").df()
    pbp["t"] = game_clock(pbp.per, pbp.mins, pbp.secs)

    rows = []
    for gid, g in pbp.groupby("game_id", sort=False):
        if g.home_score.iat[-1] == g.away_score.iat[-1]:
            continue
        m = game_metrics(g)
        h, aw = int(g.h.iat[0]), int(g.a.iat[0])
        rows.append(dict(game_id=int(gid), home=g.hn.iat[0], away=g.an.iat[0], n_big10=(h in big10) + (aw in big10), **m))
    df = pd.DataFrame(rows).merge(games[["game_id", "broadcast"]], on="game_id", how="left")
    df["tier"] = df.broadcast.fillna("").str.strip().map(lambda b: "Unknown" if not b else ("TV" if b in TV_CHANNELS else "Streaming"))
    df["group"] = df.n_big10.map({2: "conference", 1: "non-conference", 0: "other D-I"})

    summary = df.groupby("group").agg(games=("game_id", "size"),
                                      decided_at_tip=("lock", lambda s: round(100 * (s == 0).mean(), 1)),
                                      in_doubt_at_2min=("lock", lambda s: round(100 * (s >= 38).mean(), 1)),
                                      toss_up_min=("toss", lambda s: round(s.mean(), 1)))
    print(summary.to_string())
    b10 = df[df.n_big10 > 0]
    k = b10[b10.tier != "Unknown"]
    n_tv = int((k.tier == "TV").sum())
    fav = np.maximum(k.pre, 1 - k.pre)
    pick = k.loc[fav.nsmallest(n_tv).index]
    print(f"\nTV slate: {n_tv} games, {k[k.tier=='TV'].toss.mean():.1f} toss-up min/game;"
          f" odds-picked slate: {pick.toss.mean():.1f}")

    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    df.to_json(a.out, orient="records")
    print(f"\nwrote {len(df)} games to {a.out}")


if __name__ == "__main__":
    main()
