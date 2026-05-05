const API_BASE = import.meta.env.VITE_API_BASE ?? "";

async function apiFetch(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });
  const text = await res.text();
  let data = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { detail: text };
    }
  }
  if (!res.ok) {
    const msg = data?.detail ?? res.statusText;
    const err = new Error(typeof msg === "string" ? msg : JSON.stringify(msg));
    err.status = res.status;
    err.body = data;
    throw err;
  }
  return data;
}

export function login(username) {
  return apiFetch("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ username }),
  });
}

export function logout() {
  return apiFetch("/api/auth/logout", { method: "POST" });
}

export function fetchMe() {
  return apiFetch("/api/auth/me");
}

export function startGame(difficulty) {
  return apiFetch("/api/games", {
    method: "POST",
    body: JSON.stringify({ difficulty }),
  });
}

export function fetchGame(gameId) {
  return apiFetch(`/api/games/${gameId}`);
}

export function setCell(gameId, row, col, value) {
  return apiFetch(`/api/games/${gameId}/cell`, {
    method: "POST",
    body: JSON.stringify({ row, col, value }),
  });
}

export function requestHint(gameId) {
  return apiFetch(`/api/games/${gameId}/hint`, { method: "POST" });
}

export function finishGame(gameId, elapsedSeconds) {
  return apiFetch(`/api/games/${gameId}/finish`, {
    method: "POST",
    body: JSON.stringify({ elapsed_seconds: elapsedSeconds }),
  });
}

export function fetchLeaderboard() {
  return apiFetch("/api/leaderboard");
}
