import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useOutletContext } from "react-router-dom";
import { api } from "../api/client";
import { useAuth } from "../auth/AuthContext";
import MatchPitch from "../components/MatchPitch";
import MatchSquad from "../components/MatchSquad";
import {
  HALF_SECONDS,
  MATCH_SECONDS,
  exclusionLeft,
  frameAt,
  matchFeed,
  prepareMatch,
  scoreAt,
  statsAt,
} from "../match/animation";
import { MENTALITIES, currentMentality, mentalityLabel } from "../match/mentality";
import { namesAt, playerAt, substitutionFeed } from "../match/squad";
import "./Utakmica.css";

const STORAGE_KEY = "fm_live_match";
const EVENT_LABELS = { chance: "Šansa", goal: "GOL!", corner: "Korner", penalty: "Penal", penalty_saved: "Penal odbranjen", penalty_missed: "Penal promašen", exclusion: "Isključenje (15 s)", mentality: "Taktika", substitution: "Izmena" };
const STATS = [
  { key: "possession", label: "Posed", suffix: "%" },
  { key: "shots", label: "Šutevi" },
  { key: "onTarget", label: "U okvir" },
  { key: "corners", label: "Korneri" },
  { key: "fouls", label: "Faulovi" },
];
const CHANGE_DELAY = 0.5;

function playerName(match, item, slot) {
  return playerAt(match, item.side, slot, item.from ?? item.time)?.last_name ?? "";
}

function feedDetail(match, item) {
  if (item.type === "mentality") {
    return mentalityLabel(item.mentality);
  }
  if (item.type === "substitution") {
    return `${item.playerIn} za ${item.playerOut}`;
  }
  const name = playerName(match, item, item.slot);
  const assist = item.type === "goal" && item.assist !== null ? playerName(match, item, item.assist) : "";
  return assist ? `${name} (asist. ${assist})` : name;
}

function loadSaved(managerId) {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY));
    return saved && saved.managerId === managerId ? saved : null;
  } catch {
    return null;
  }
}

function saveProgress(managerId, fixtureId, clock) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify({ managerId, fixtureId, clock }));
}

function clearProgress() {
  localStorage.removeItem(STORAGE_KEY);
}

function formatClock(seconds) {
  const whole = Math.floor(seconds);
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, "0")}`;
}

export default function Utakmica() {
  const { manager } = useAuth();
  const { reloadSeason, setMatchOn } = useOutletContext();
  const [nextFixture, setNextFixture] = useState(undefined);
  const [match, setMatch] = useState(null);
  const [roundResults, setRoundResults] = useState([]);
  const [clock, setClock] = useState(0);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState("");
  const [changing, setChanging] = useState(false);
  const [squad, setSquad] = useState([]);
  const finishing = useRef(false);

  const prepared = useMemo(() => (match ? prepareMatch(match) : null), [match]);
  const finished = clock >= MATCH_SECONDS;
  const second = Math.floor(clock);

  async function loadNext() {
    try {
      const fixtures = await api("/me/fixtures");
      const live = fixtures.find((f) => f.live);
      if (live) {
        await openMatch(live.id);
        return;
      }
      setNextFixture(fixtures.find((f) => !f.played) ?? null);
    } catch {
      setNextFixture(null);
    }
  }

  async function openMatch(fixtureId, startClock) {
    const detail = await api(`/fixtures/${fixtureId}`);
    const round = await api(`/seasons/current/rounds/${detail.round}`);
    if (detail.live) {
      setSquad((await api("/me/club")).players);
    }
    setRoundResults(round);
    setClock(prepareMatch(detail) ? Math.max(startClock ?? 0, detail.clock) : MATCH_SECONDS);
    setMatch(detail);
  }

  useEffect(() => {
    const saved = loadSaved(manager.id);
    if (saved) {
      openMatch(saved.fixtureId, saved.clock).catch(() => {
        clearProgress();
        loadNext();
      });
    } else {
      loadNext();
    }
  }, []);

  const playing = Boolean(match) && !finished;

  useEffect(() => {
    setMatchOn(playing);
    return () => setMatchOn(false);
  }, [playing]);

  useEffect(() => {
    if (!match || finished) {
      return undefined;
    }
    let frame;
    let last = performance.now();
    function step(now) {
      const delta = Math.min((now - last) / 1000, 0.1);
      last = now;
      setClock((current) => Math.min(current + delta, MATCH_SECONDS));
      frame = requestAnimationFrame(step);
    }
    frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  }, [match, finished]);

  useEffect(() => {
    if (!match) {
      return;
    }
    if (!finished) {
      saveProgress(manager.id, match.id, second);
    } else if (!match.live) {
      clearProgress();
    }
  }, [match, second, finished]);

  useEffect(() => {
    if (match?.live && finished) {
      finishMatch();
    }
  }, [match, finished]);

  async function finishMatch() {
    if (finishing.current) {
      return;
    }
    finishing.current = true;
    setError("");
    try {
      const detail = await api(`/fixtures/${match.id}/finish`, { method: "POST" });
      setRoundResults(await api(`/seasons/current/rounds/${detail.round}`));
      setMatch(detail);
      reloadSeason();
    } catch (err) {
      setError(err.message);
    } finally {
      finishing.current = false;
    }
  }

  async function changeMatch(path, change) {
    setChanging(true);
    setError("");
    try {
      const time = Math.min(Math.round((clock + CHANGE_DELAY) * 10) / 10, MATCH_SECONDS - 0.1);
      setMatch(await api(`/fixtures/${match.id}/${path}`, { method: "POST", body: { ...change, second: time } }));
      return true;
    } catch (err) {
      setError(err.message);
      return false;
    } finally {
      setChanging(false);
    }
  }

  async function startMatch() {
    setStarting(true);
    setError("");
    try {
      const results = await api("/seasons/current/rounds/play", { method: "POST" });
      reloadSeason();
      const mine = results.find(
        (f) => f.home_club.id === manager.club.id || f.away_club.id === manager.club.id
      );
      if (!mine) {
        setError("Tvoj klub nema utakmicu u ovom kolu.");
        return;
      }
      saveProgress(manager.id, mine.id, 0);
      await openMatch(mine.id, 0);
    } catch (err) {
      setError(err.message);
    } finally {
      setStarting(false);
    }
  }

  function backToStart() {
    setMatch(null);
    setClock(0);
    setRoundResults([]);
    setNextFixture(undefined);
    loadNext();
  }

  if (!match) {
    if (nextFixture === undefined) {
      return <p className="page-subtitle">Učitavanje...</p>;
    }

    return (
      <>
        <h1 className="page-title">Utakmica</h1>
        {error && <p className="form-error um-error" role="alert">{error}</p>}

        {nextFixture === null ? (
          <div className="card um-pre">
            <p>Nema utakmica za igranje. Sezona nije pokrenuta ili je završena.</p>
            <Link to="/" className="btn btn-outline">Na početnu</Link>
          </div>
        ) : (
          <div className="card um-pre">
            <p className="muted-text">
              {nextFixture.round}. kolo · {nextFixture.home_club.id === manager.club.id ? "domaćin" : "gost"}
            </p>
            <div className="um-pre-teams">
              <span>{nextFixture.home_club.name}</span>
              <span className="um-vs">VS</span>
              <span>{nextFixture.away_club.name}</span>
            </div>
            <p className="muted-text">
              Utakmica traje 2 × 2 minuta. Pre početka proveri <Link to="/tim">postavu</Link>.
            </p>
            <button type="button" className="btn btn-primary um-start" onClick={startMatch} disabled={starting}>
              {starting ? "Igra se kolo..." : "Počni utakmicu"}
            </button>
          </div>
        )}
      </>
    );
  }

  const mySide = match.home_club.id === manager.club.id ? "home" : "away";
  const score = scoreAt(match, clock);
  const stats = statsAt(match, clock);
  const mentality = currentMentality(match, mySide);
  const frame = prepared ? frameAt(prepared, clock) : null;
  const exclusion = {
    home: exclusionLeft(match, "home", clock),
    away: exclusionLeft(match, "away", clock),
  };
  const kits = { home: match.home_kit, away: match.away_kit };
  const rivalSide = mySide === "home" ? "away" : "home";
  const teamName = (side) => (side === "home" ? match.home_club.name : match.away_club.name);

  const feed = [...matchFeed(match), ...substitutionFeed(match)].filter((e) => e.time <= clock);
  if (clock >= HALF_SECONDS) {
    feed.push({ time: HALF_SECONDS, type: "half" });
  }
  if (finished) {
    feed.push({ time: MATCH_SECONDS, type: "end" });
  }
  feed.sort((a, b) => b.time - a.time);

  let period = "1. poluvreme";
  if (finished) {
    period = "Kraj";
  } else if (clock >= HALF_SECONDS) {
    period = "2. poluvreme";
  }

  return (
    <div className="um-stage">
      <div className="card um-board">
        <div className="um-team">
          <span className={mySide === "home" ? "um-color mine" : "um-color"} style={{ background: kits.home }} aria-hidden="true" />
          <span>{match.home_club.name}</span>
          {exclusion.home > 0 && <span className="um-excl">Isklj. {exclusion.home}s</span>}
        </div>
        <div className="um-center">
          <div className="um-score">{score.home} : {score.away}</div>
          <div className="um-clock">{formatClock(clock)} · {period}</div>
        </div>
        <div className="um-team away">
          {exclusion.away > 0 && <span className="um-excl">Isklj. {exclusion.away}s</span>}
          <span>{match.away_club.name}</span>
          <span className={mySide === "away" ? "um-color mine" : "um-color"} style={{ background: kits.away }} aria-hidden="true" />
        </div>
      </div>

      {frame ? (
        <MatchPitch frame={frame} mySide={mySide} names={namesAt(match, clock)} kits={kits} />
      ) : (
        <p className="card muted-text">Za ovu utakmicu nema snimka. Prikazan je konačan rezultat.</p>
      )}

      {error && (
        <div className="form-error um-live-error" role="alert">
          <span>{error}</span>
          {finished && match.live && (
            <button type="button" className="btn btn-outline" onClick={finishMatch}>Pokušaj ponovo</button>
          )}
        </div>
      )}

      {match.live && !finished && (
        <div className="um-manage">
          <div className="um-tactics" role="group" aria-label="Taktika">
            {MENTALITIES.map((item) => (
              <button
                key={item.value}
                type="button"
                className={mentality === item.value ? "um-tactic active" : "um-tactic"}
                aria-pressed={mentality === item.value}
                title={`${item.description}. Važi od sledeće akcije.`}
                disabled={changing}
                onClick={() => mentality !== item.value && changeMatch("mentality", { mentality: item.value })}
              >
                {item.label}
              </button>
            ))}
          </div>
          <MatchSquad
            match={match}
            side={mySide}
            squad={squad}
            clock={clock}
            excludedSlot={frame?.excluded[mySide] ?? null}
            busy={changing}
            onChange={(playerOut, playerIn) =>
              changeMatch("substitution", { player_out: playerOut, player_in: playerIn })
            }
          />
        </div>
      )}

      <div className="um-controls">
        <span className="muted-text">
          <span className="um-legend mine" style={{ background: kits[mySide] }} aria-hidden="true" /> tvoj tim
          <span className="um-legend" style={{ background: kits[rivalSide] }} aria-hidden="true" /> protivnik
        </span>
        {!finished && (
          <button type="button" className="btn btn-outline" onClick={() => setClock(MATCH_SECONDS)}>
            Preskoči do kraja
          </button>
        )}
      </div>

      <div className="um-bottom">
        <section className="card um-feed">
          <h2>Prenos</h2>
          {feed.length === 0 && <p className="muted-text">Utakmica je počela.</p>}
          <ul>
            {feed.map((item, index) => (
              <li key={`${item.time}-${item.type}-${index}`} className={item.type === "goal" ? "goal" : undefined}>
                <span className="um-time">{formatClock(item.time)}</span>
                {item.type === "half" && <span className="strong">Poluvreme</span>}
                {item.type === "end" && <span className="strong">Kraj utakmice</span>}
                {item.side && (
                  <>
                    <span className="um-event">{item.breakaway ? "Šansa 1 na 1" : EVENT_LABELS[item.type]}</span>
                    <span className="um-detail">{feedDetail(match, item)}</span>
                    <span className="muted-text um-feed-team">{teamName(item.side)}</span>
                  </>
                )}
              </li>
            ))}
          </ul>
        </section>

        <section className="card um-stats">
          <h2>Statistika</h2>
          <ul>
            {STATS.map(({ key, label, suffix = "" }) => (
              <li key={key}>
                <strong>{stats.home[key]}{suffix}</strong>
                <span className="muted-text">{label}</span>
                <strong>{stats.away[key]}{suffix}</strong>
              </li>
            ))}
          </ul>
        </section>

        {finished && !match.live && (
          <section className="card um-results">
            <h2>Rezultati {match.round}. kola</h2>
            <ul>
              {roundResults.map((f) => (
                <li key={f.id} className={f.id === match.id ? "mine" : undefined}>
                  <span className="um-res-home">{f.home_club.name}</span>
                  <span className="um-res-score">{f.home_goals} : {f.away_goals}</span>
                  <span className="um-res-away">{f.away_club.name}</span>
                </li>
              ))}
            </ul>
            <div className="um-actions">
              <Link to="/tabela" className="btn btn-outline">Tabela</Link>
              <button type="button" className="btn btn-primary" onClick={backToStart}>
                Sledeće kolo
              </button>
            </div>
          </section>
        )}
      </div>
    </div>
  );
}