import { useEffect, useState } from "react";

// Όταν τρέχει σε dev (port 5173) μιλάει με localhost:8000, όταν γίνει build σερβίρεται από το ίδιο origin
const API_BASE = import.meta.env.DEV ? "http://localhost:8000" : "";

export default function App() {
  const [data, setData] = useState({ frozen: false, ends_at: null, teams: [] });
  const [connected, setConnected] = useState(false);
  const [timeLeft, setTimeLeft] = useState("--:--");
  const [showAdmin, setShowAdmin] = useState(false);
  const [adminKey, setAdminKey] = useState("");
  const [minutes, setMinutes] = useState(50);

  // 1. Live Updates (SSE + αξιόπιστο Polling fallback για Cloudflare)
  useEffect(() => {
    let active = true;

    const fetchLeaderboard = async () => {
      try {
        const res = await fetch(`${API_BASE}/api/leaderboard`);
        if (res.ok && active) {
          const parsed = await res.json();
          setData(parsed);
          setConnected(true);
        }
      } catch {
        if (active) setConnected(false);
      }
    };

    // Φέρνει αμέσως τα δεδομένα και ανανεώνει κάθε 1.5 δευτερόλεπτο
    fetchLeaderboard();
    const pollId = setInterval(fetchLeaderboard, 1500);

    // Κρατάει και το SSE για instant push όταν είσαι τοπικά
    const es = new EventSource(`${API_BASE}/api/events`);
    es.onmessage = (event) => {
      try {
        setData(JSON.parse(event.data));
        setConnected(true);
      } catch {}
    };

    return () => {
      active = false;
      clearInterval(pollId);
      es.close();
    };
  }, []);

  // 2. Countdown Timer
  useEffect(() => {
    if (!data.ends_at) {
      setTimeLeft("50:00");
      return;
    }
    const tick = () => {
      const diff = new Date(data.ends_at).getTime() - Date.now();
      if (diff <= 0) {
        setTimeLeft("00:00");
        return;
      }
      const mins = Math.floor(diff / 60000);
      const secs = Math.floor((diff % 60000) / 1000);
      setTimeLeft(
        `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`
      );
    };
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, [data.ends_at]);

  // 3. Admin Actions
  const callAdmin = async (endpoint, body = null) => {
    const res = await fetch(`${API_BASE}/api/admin/${endpoint}`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Admin-Key": adminKey,
      },
      body: body ? JSON.stringify(body) : null,
    });
    if (!res.ok) {
      alert("Λάθος Admin Key ή σφάλμα server!");
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col justify-between p-6 md:p-10 font-sans">
      {/* Header */}
      <div className="max-w-5xl w-full mx-auto">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-800 pb-6">
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-3xl md:text-4xl font-extrabold tracking-tight text-white">
                Refund Rescue
              </h1>
              <span
                className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium ${
                  connected
                    ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/20"
                    : "bg-rose-500/10 text-rose-400 border border-rose-500/20"
                }`}
              >
                <span
                  className={`w-2 h-2 rounded-full ${
                    connected ? "bg-emerald-400 animate-pulse" : "bg-rose-400"
                  }`}
                />
                {connected ? "LIVE" : "RECONNECTING"}
              </span>
            </div>
            <p className="text-slate-400 mt-1 text-sm md:text-base">
              S4S MCP Workshop • Live Leaderboard (Scored in Euros)
            </p>
          </div>

          {/* Timer & Status Badge */}
          <div className="flex items-center gap-4">
            {data.frozen && (
              <span className="px-4 py-2 rounded-xl bg-amber-500/20 border border-amber-500/40 text-amber-300 font-bold tracking-wider uppercase text-sm">
                Board Frozen
              </span>
            )}
            <div className="bg-slate-900 border border-slate-800 px-5 py-3 rounded-2xl text-right">
              <div className="text-xs uppercase tracking-wider text-slate-400">
                Time Remaining
              </div>
              <div
                className={`text-3xl font-mono font-bold ${
                  timeLeft === "00:00" || data.frozen
                    ? "text-rose-400"
                    : "text-cyan-400"
                }`}
              >
                {timeLeft}
              </div>
            </div>
          </div>
        </div>

        {/* Leaderboard Table */}
        <div className="mt-8 bg-slate-900/70 border border-slate-800 rounded-2xl overflow-hidden shadow-2xl">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-800 bg-slate-900 text-slate-400 text-xs uppercase tracking-wider">
                <th className="py-4 px-6 w-16">#</th>
                <th className="py-4 px-6">Team</th>
                <th className="py-4 px-6 text-right">Score</th>
                <th className="py-4 px-6">Last Run</th>
                <th className="py-4 px-6">Now</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70 text-base md:text-lg">
              {data.teams.length === 0 ? (
                <tr>
                  <td
                    colSpan={5}
                    className="py-16 text-center text-slate-500 text-base"
                  >
                    Waiting for teams to join with{" "}
                    <code className="bg-slate-800 text-slate-300 px-2 py-1 rounded">
                      uv run join.py "Team Name"
                    </code>
                  </td>
                </tr>
              ) : (
                data.teams.map((team, idx) => {
                  const rank = idx + 1;
                  const isRunning = team.now.startsWith("running");
                  const scorePositive = team.score >= 0;

                  return (
                    <tr
                      key={team.team_id}
                      className="hover:bg-slate-800/40 transition-colors"
                    >
                      <td className="py-4 px-6 font-bold">
                        {rank === 1 ? (
                          <span className="text-amber-400 text-xl">1</span>
                        ) : rank === 2 ? (
                          <span className="text-slate-300 text-xl">2</span>
                        ) : rank === 3 ? (
                          <span className="text-amber-600 text-xl">3</span>
                        ) : (
                          <span className="text-slate-500">{rank}</span>
                        )}
                      </td>
                      <td className="py-4 px-6 font-semibold text-white">
                        {team.team_name}
                      </td>
                      <td
                        className={`py-4 px-6 text-right font-mono font-bold text-xl ${
                          scorePositive ? "text-emerald-400" : "text-rose-400"
                        }`}
                      >
                        {scorePositive ? `+€${team.score}` : `-€${Math.abs(team.score)}`}
                      </td>
                      <td className="py-4 px-6 text-slate-300 text-sm md:text-base">
                        {team.last_run}
                      </td>
                      <td className="py-4 px-6 text-sm md:text-base">
                        {isRunning ? (
                          <span className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-cyan-500/10 text-cyan-300 border border-cyan-500/20 font-medium">
                            <span className="w-2 h-2 rounded-full bg-cyan-400 animate-ping" />
                            {team.now}
                          </span>
                        ) : (
                          <span className="text-slate-500">{team.now}</span>
                        )}
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Footer & Hidden Admin Controls */}
      <div className="max-w-5xl w-full mx-auto mt-8 pt-4 border-t border-slate-900 flex flex-col gap-4">
        <div className="flex justify-between items-center text-xs text-slate-500">
          <span>+€20 correct • -€20 wrong refusal • -refund amount on bad payout</span>
          <button
            onClick={() => setShowAdmin(!showAdmin)}
            className="text-slate-600 hover:text-slate-300 transition-colors"
          >
            Admin Controls
          </button>
        </div>

        {showAdmin && (
          <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl flex flex-wrap items-center gap-3">
            <input
              type="password"
              placeholder="Admin Key"
              value={adminKey}
              onChange={(e) => setAdminKey(e.target.value)}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-sm text-white"
            />
            <div className="flex items-center gap-1">
              <input
                type="number"
                value={minutes}
                onChange={(e) => setMinutes(Number(e.target.value))}
                className="w-16 bg-slate-950 border border-slate-700 rounded-lg px-2 py-1.5 text-sm text-white"
              />
              <button
                onClick={() => callAdmin("start", { minutes })}
                className="bg-emerald-600 hover:bg-emerald-500 text-white px-3 py-1.5 rounded-lg text-sm font-medium"
              >
                Start Timer
              </button>
            </div>
            <button
              onClick={() => callAdmin("freeze", { frozen: !data.frozen })}
              className="bg-amber-600 hover:bg-amber-500 text-white px-3 py-1.5 rounded-lg text-sm font-medium"
            >
              {data.frozen ? "Unfreeze Board" : "Freeze Board"}
            </button>
            <button
              onClick={() => {
                if (confirm("Σίγουρα θέλεις να διαγράψεις όλες τις ομάδες και τα σκορ;")) {
                  callAdmin("reset");
                }
              }}
              className="bg-rose-600 hover:bg-rose-500 text-white px-3 py-1.5 rounded-lg text-sm font-medium ml-auto"
            >
              Reset All
            </button>
          </div>
        )}
      </div>
    </div>
  );
}