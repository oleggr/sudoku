import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  fetchGame,
  fetchLeaderboard,
  fetchMe,
  finishGame,
  login,
  logout,
  requestHint,
  setCell,
  startGame,
} from "./api.js";
import { useI18n } from "./i18n/I18nProvider.jsx";
import { useTheme } from "./theme/ThemeProvider.jsx";

const DIFFICULTIES = ["easy", "medium", "hard", "expert"];

function emptyPencil() {
  return Array.from({ length: 9 }, () => Array(9).fill(0));
}

function toggleBit(mask, digit) {
  const bit = 1 << digit;
  return (mask ^ bit) >>> 0;
}

function hasBit(mask, digit) {
  return ((mask >>> 0) & (1 << digit)) !== 0;
}

function isBoardFilled(puzzle, userGrid) {
  for (let r = 0; r < 9; r += 1) {
    for (let c = 0; c < 9; c += 1) {
      if (puzzle[r][c] === 0 && (userGrid[r][c] === null || userGrid[r][c] === undefined)) {
        return false;
      }
    }
  }
  return true;
}

function formatTime(sec) {
  const m = Math.floor(sec / 60);
  const s = sec % 60;
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

/** Сколько раз цифра 1..9 уже стоит на поле (данные + ввод игрока). */
function countDigitsOnBoard(puzzle, userGrid) {
  const counts = { 1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0, 7: 0, 8: 0, 9: 0 };
  for (let r = 0; r < 9; r += 1) {
    for (let c = 0; c < 9; c += 1) {
      const v = puzzle[r][c] !== 0 ? puzzle[r][c] : userGrid[r][c];
      if (v != null && v >= 1 && v <= 9) counts[v] += 1;
    }
  }
  return counts;
}

/** Отображаемое значение клетки: подсказка из условия или ввод игрока */
function cellDisplay(puzzle, userGrid, r, c) {
  if (puzzle[r][c] !== 0) return puzzle[r][c];
  const u = userGrid[r][c];
  return u == null ? null : u;
}

export default function App() {
  const { t } = useI18n();
  const { theme, toggleTheme } = useTheme();

  const [me, setMe] = useState(null);
  const [authLoading, setAuthLoading] = useState(true);
  const [loginName, setLoginName] = useState("");
  const [game, setGame] = useState(null);
  const [difficulty, setDifficulty] = useState("medium");
  const [pencilMarks, setPencilMarks] = useState(() => emptyPencil());
  const [pencilMode, setPencilMode] = useState(false);
  const [selected, setSelected] = useState(null);
  const [seconds, setSeconds] = useState(0);
  const [banner, setBanner] = useState(null);
  const [leaderboard, setLeaderboard] = useState([]);
  const [busy, setBusy] = useState(false);

  const refreshLeaderboard = useCallback(async () => {
    try {
      const rows = await fetchLeaderboard();
      setLeaderboard(rows);
    } catch {
      setLeaderboard([]);
    }
  }, []);

  useEffect(() => {
    (async () => {
      try {
        const u = await fetchMe();
        setMe(u);
      } catch {
        setMe(null);
      } finally {
        setAuthLoading(false);
      }
    })();
  }, []);

  useEffect(() => {
    refreshLeaderboard();
  }, [refreshLeaderboard]);

  useEffect(() => {
    if (!game || game.status !== "active") return undefined;
    const id = setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => clearInterval(id);
  }, [game?.id, game?.status]);

  const onLogin = async (e) => {
    e.preventDefault();
    setBanner(null);
    setBusy(true);
    try {
      const u = await login(loginName.trim());
      setMe(u);
      setLoginName("");
    } catch (err) {
      setBanner({ type: "error", text: err.message || t("error.generic") });
    } finally {
      setBusy(false);
    }
  };

  const onLogout = async () => {
    setBanner(null);
    try {
      await logout();
    } catch {
      /* ignore */
    }
    setMe(null);
    setGame(null);
    setPencilMarks(emptyPencil());
    setSelected(null);
    setSeconds(0);
  };

  const newGame = async () => {
    if (!me) return;
    setBanner(null);
    setBusy(true);
    try {
      const g = await startGame(difficulty);
      setGame(g);
      setPencilMarks(emptyPencil());
      setSelected(null);
      setSeconds(0);
    } catch (err) {
      setBanner({ type: "error", text: err.message || t("error.generic") });
    } finally {
      setBusy(false);
    }
  };

  const tryFinish = useCallback(
    async (gState, elapsed) => {
      if (!gState || gState.status !== "active") return;
      if (!isBoardFilled(gState.puzzle, gState.user_grid)) return;
      setBusy(true);
      try {
        const res = await finishGame(gState.id, elapsed);
        setGame((prev) =>
          prev && prev.id === gState.id
            ? { ...prev, status: res.status, score: res.score, elapsed_seconds: res.elapsed_seconds }
            : prev
        );
        if (res.status === "won") {
          setBanner({ type: "success", text: t("game.won", { score: res.score }) });
          const u = await fetchMe();
          setMe(u);
          refreshLeaderboard();
        }
      } catch (err) {
        setBanner({ type: "error", text: err.message || t("error.generic") });
      } finally {
        setBusy(false);
      }
    },
    [refreshLeaderboard, t]
  );

  const finalizeState = useCallback(
    async (merged, elapsedOverride) => {
      setGame(merged);
      if (merged.status === "lost") {
        setBanner({ type: "error", text: t("game.lost") });
        return;
      }
      if (merged.status === "active" && isBoardFilled(merged.puzzle, merged.user_grid)) {
        const elapsed = elapsedOverride ?? seconds;
        await tryFinish(merged, elapsed);
      }
    },
    [seconds, t, tryFinish]
  );

  const onSelectCell = (r, c) => {
    if (!game || game.status !== "active") return;
    setSelected([r, c]);
  };

  const onDigit = async (digit) => {
    if (!game || game.status !== "active" || !selected) return;
    const [r, c] = selected;
    if (game.puzzle[r][c] !== 0) return;
    if (digitCounts && digitCounts[digit] >= 9) return;

    if (pencilMode) {
      setPencilMarks((pm) => {
        const copy = pm.map((row) => row.slice());
        copy[r][c] = toggleBit(copy[r][c], digit);
        return copy;
      });
      return;
    }

    setBusy(true);
    setBanner(null);
    try {
      const res = await setCell(game.id, r, c, digit);
      const merged = {
        ...game,
        user_grid: res.user_grid,
        errors_grid: res.errors_grid,
        mistakes: res.mistakes,
        status: res.status,
      };
      await finalizeState(merged);
      setPencilMarks((pm) => {
        const copy = pm.map((row) => row.slice());
        copy[r][c] = 0;
        return copy;
      });
    } catch (err) {
      setBanner({ type: "error", text: err.message || t("error.generic") });
    } finally {
      setBusy(false);
    }
  };

  const onClear = async () => {
    if (!game || game.status !== "active" || !selected) return;
    const [r, c] = selected;
    if (game.puzzle[r][c] !== 0) return;
    if (pencilMode) {
      setPencilMarks((pm) => {
        const copy = pm.map((row) => row.slice());
        copy[r][c] = 0;
        return copy;
      });
      return;
    }
    setBusy(true);
    try {
      const res = await setCell(game.id, r, c, 0);
      const merged = {
        ...game,
        user_grid: res.user_grid,
        errors_grid: res.errors_grid,
        mistakes: res.mistakes,
        status: res.status,
      };
      await finalizeState(merged);
    } catch (err) {
      setBanner({ type: "error", text: err.message || t("error.generic") });
    } finally {
      setBusy(false);
    }
  };

  const onHint = async () => {
    if (!game || game.status !== "active") return;
    setBusy(true);
    setBanner(null);
    try {
      await requestHint(game.id);
      const g2 = await fetchGame(game.id);
      await finalizeState(g2);
    } catch (err) {
      setBanner({ type: "error", text: err.message || t("error.generic") });
    } finally {
      setBusy(false);
    }
  };

  const diffLabel = useMemo(
    () => ({
      easy: t("game.easy"),
      medium: t("game.medium"),
      hard: t("game.hard"),
      expert: t("game.expert"),
    }),
    [t]
  );

  const digitCounts = useMemo(() => {
    if (!game) return null;
    return countDigitsOnBoard(game.puzzle, game.user_grid);
  }, [game]);

  const selectedDigit = useMemo(() => {
    if (!game || !selected) return null;
    const [sr, sc] = selected;
    const v = game.puzzle[sr][sc] !== 0 ? game.puzzle[sr][sc] : game.user_grid[sr][sc];
    if (v == null || v < 1 || v > 9) return null;
    return v;
  }, [game, selected]);

  return (
    <div className="layout">
      <header className="topbar">
        <div>
          <h1>{t("app.title")}</h1>
          <p className="subtitle">{t("app.subtitle")}</p>
        </div>
        <div className="row">
          <button type="button" className="btn" onClick={toggleTheme}>
            {t("theme.toggle")}: {theme === "dark" ? t("theme.dark") : t("theme.light")}
          </button>
        </div>
      </header>

      {authLoading ? (
        <p className="muted">…</p>
      ) : !me ? (
        <>
          {banner && (
            <div
              className={`banner ${banner.type === "error" ? "error" : "success"}`}
              style={{ marginBottom: "0.75rem" }}
            >
              {banner.text}
            </div>
          )}
          <section className="card" style={{ marginBottom: "1rem" }}>
          <form className="login-form" onSubmit={onLogin}>
            <label>
              {t("auth.username")}{" "}
              <input
                className="input"
                value={loginName}
                onChange={(e) => setLoginName(e.target.value)}
                placeholder={t("auth.placeholder")}
              />
            </label>
            <button className="btn primary" type="submit" disabled={busy}>
              {t("auth.login")}
            </button>
          </form>
        </section>
        </>
      ) : (
        <>
          <section className="card" style={{ marginBottom: "1rem" }}>
            <div className="row" style={{ justifyContent: "space-between" }}>
              <div>
                <strong>{me.username}</strong>
                <div className="stats">
                  <span>
                    {t("profile.total")}: {me.total_score}
                  </span>
                  <span>
                    {t("profile.week")}: {me.weekly_score}
                  </span>
                </div>
              </div>
              <button type="button" className="btn" onClick={onLogout}>
                {t("auth.logout")}
              </button>
            </div>
          </section>

          <section className="card grid-wrap">
            <div className="row" style={{ width: "100%", justifyContent: "space-between" }}>
              <div className="row">
                <label>
                  {t("game.difficulty")}{" "}
                  <select
                    className="btn"
                    value={difficulty}
                    onChange={(e) => setDifficulty(e.target.value)}
                    disabled={busy || (game && game.status === "active")}
                  >
                    {DIFFICULTIES.map((d) => (
                      <option key={d} value={d}>
                        {diffLabel[d]}
                      </option>
                    ))}
                  </select>
                </label>
                <button type="button" className="btn primary" onClick={newGame} disabled={busy}>
                  {t("game.new")}
                </button>
              </div>
              <div className="stats">
                <span>
                  {t("game.stopwatch")}: {formatTime(seconds)}
                </span>
                <span>
                  {t("game.mistakes")}: {game ? `${game.mistakes}/3` : "0/3"}
                </span>
                <span>
                  {t("game.hintsUsed")}: {game ? `${game.hints_used}/3` : "0/3"}
                </span>
              </div>
            </div>

            {banner && (
              <div className={`banner ${banner.type === "error" ? "error" : "success"}`}>{banner.text}</div>
            )}

            {game && (
              <>
                <div className="board" role="grid" aria-label="sudoku">
                  {Array.from({ length: 81 }, (_, i) => {
                    const r = Math.floor(i / 9);
                    const c = i % 9;
                    const given = game.puzzle[r][c] !== 0;
                    const val = given ? game.puzzle[r][c] : game.user_grid[r][c];
                    const wrong = !given && game.errors_grid?.[r]?.[c] === true;
                    const isSelected = selected && selected[0] === r && selected[1] === c;
                    const thickR = (c + 1) % 3 === 0 && c < 8;
                    const thickB = (r + 1) % 3 === 0 && r < 8;
                    const axisOn = selected && selectedDigit != null;
                    const axisRow = axisOn && selected[0] === r;
                    const axisCol = axisOn && selected[1] === c;
                    const sameDigit =
                      selectedDigit != null &&
                      val != null &&
                      val !== 0 &&
                      val === selectedDigit;
                    const cls = [
                      "cell",
                      given ? "given" : "user",
                      wrong ? "wrong" : "",
                      axisRow ? "axis-row" : "",
                      axisCol ? "axis-col" : "",
                      sameDigit ? "same-digit" : "",
                      isSelected ? "selected" : "",
                      thickR ? "block-r" : "",
                      thickB ? "block-b" : "",
                    ]
                      .filter(Boolean)
                      .join(" ");

                    return (
                      <div
                        key={`${r}-${c}`}
                        className={cls}
                        role="gridcell"
                        tabIndex={0}
                        onClick={() => onSelectCell(r, c)}
                        onKeyDown={(e) => {
                          if (e.key >= "1" && e.key <= "9") {
                            e.preventDefault();
                            void onDigit(Number(e.key));
                          }
                          if (e.key === "Backspace" || e.key === "Delete") {
                            e.preventDefault();
                            void onClear();
                          }
                        }}
                      >
                        {!given && val == null && pencilMarks[r][c] !== 0 ? (
                          <div className="pencil">
                            {[1, 2, 3, 4, 5, 6, 7, 8, 9].map((d) => (
                              <span key={d}>{hasBit(pencilMarks[r][c], d) ? d : ""}</span>
                            ))}
                          </div>
                        ) : (
                          val != null && val !== 0 && <span>{val}</span>
                        )}
                      </div>
                    );
                  })}
                </div>

                <div className="controls">
                  <button
                    type="button"
                    className={`btn ${pencilMode ? "primary" : ""}`}
                    onClick={() => setPencilMode((x) => !x)}
                    disabled={game.status !== "active"}
                  >
                    {t("game.pencil")}
                  </button>
                  <button type="button" className="btn" onClick={onHint} disabled={busy || game.status !== "active"}>
                    {t("game.hint")}
                  </button>
                  <button type="button" className="btn" onClick={onClear} disabled={busy || game.status !== "active"}>
                    {t("game.clearCell")}
                  </button>
                </div>

                <div className="numpad">
                  {[1, 2, 3, 4, 5, 6, 7, 8, 9].map((d) => {
                    const ninePlaced = digitCounts != null && digitCounts[d] >= 9;
                    return (
                      <button
                        type="button"
                        key={d}
                        className="btn"
                        disabled={busy || game.status !== "active" || ninePlaced}
                        onClick={() => void onDigit(d)}
                      >
                        {d}
                      </button>
                    );
                  })}
                </div>
              </>
            )}

            {!game && <p style={{ color: "var(--muted)" }}>{t("game.pressNew")}</p>}
          </section>
        </>
      )}

      <section className="card leaderboard">
        <h2>{t("leaderboard.title")}</h2>
        {leaderboard.length === 0 ? (
          <p style={{ color: "var(--muted)" }}>{t("leaderboard.empty")}</p>
        ) : (
          <ol>
            {leaderboard.map((row) => (
              <li key={row.user.id}>
                {row.user.username} — {row.weekly_score} {t("leaderboard.points")}
              </li>
            ))}
          </ol>
        )}
      </section>
    </div>
  );
}
