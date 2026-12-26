import { useEffect, useState } from "react";
import { useOutletContext } from "react-router-dom";
import { api } from "../api/client";
import { useAuth } from "../auth/AuthContext";
import "./Raspored.css";

function outcome(fixture, clubId) {
  const home = fixture.home_club.id === clubId;
  const mine = home ? fixture.home_goals : fixture.away_goals;
  const theirs = home ? fixture.away_goals : fixture.home_goals;
  if (mine > theirs) {
    return { code: "P", label: "Pobeda", className: "win" };
  }
  if (mine === theirs) {
    return { code: "N", label: "Nerešeno", className: "draw" };
  }
  return { code: "I", label: "Poraz", className: "loss" };
}

function TeamName({ club, clubId }) {
  return club.id === clubId ? <strong>{club.name}</strong> : club.name;
}

export default function Raspored() {
  const { manager } = useAuth();
  const { season } = useOutletContext();
  const [fixtures, setFixtures] = useState(null);
  const [roundFixtures, setRoundFixtures] = useState([]);
  const [half, setHalf] = useState(1);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!season) {
      return;
    }
    const requests = [api("/me/fixtures")];
    if (!season.finished) {
      requests.push(api(`/seasons/current/rounds/${season.current_round}`));
    }
    Promise.all(requests)
      .then(([mine, round = []]) => {
        setFixtures(mine);
        setRoundFixtures(round);
      })
      .catch((err) => setError(err.message));
  }, [season]);

  if (season === null) {
    return (
      <>
        <h1 className="page-title">Raspored</h1>
        <p className="page-subtitle">Sezona još nije pokrenuta. Pokreni je sa početne strane.</p>
      </>
    );
  }
  if (error) {
    return <p className="form-error" role="alert">{error}</p>;
  }
  if (!season || !fixtures) {
    return <p className="page-subtitle">Učitavanje rasporeda...</p>;
  }

  const clubId = manager.club.id;
  const halfSize = season.total_rounds / 2;
  const shown = fixtures.filter((f) => (half === 1 ? f.round <= halfSize : f.round > halfSize));
  const nextRound = season.finished ? null : season.current_round;

  return (
    <>
      <h1 className="page-title">Raspored</h1>
      <p className="page-subtitle">
        {manager.club.name} · sezona {season.year} · {season.total_rounds} kola, svako sa svakim dvaput
      </p>

      <div className="schedule">
        <section className="card schedule-main">
          <div className="chips">
            <button
              type="button"
              className={half === 1 ? "chip active" : "chip"}
              aria-pressed={half === 1}
              onClick={() => setHalf(1)}
            >
              Prvi deo (1–{halfSize}. kolo)
            </button>
            <button
              type="button"
              className={half === 2 ? "chip active" : "chip"}
              aria-pressed={half === 2}
              onClick={() => setHalf(2)}
            >
              Drugi deo ({halfSize + 1}–{season.total_rounds}. kolo)
            </button>
          </div>

          <ul className="fixtures">
            {shown.map((fixture) => {
              const result = fixture.played ? outcome(fixture, clubId) : null;
              return (
                <li key={fixture.id} className={fixture.round === nextRound ? "fixture next" : "fixture"}>
                  <span className="fixture-round">{fixture.round}. kolo</span>
                  <span className="fixture-teams">
                    <TeamName club={fixture.home_club} clubId={clubId} />
                    {" – "}
                    <TeamName club={fixture.away_club} clubId={clubId} />
                  </span>
                  <span className="fixture-right">
                    {result && (
                      <>
                        <span className="fixture-score">{fixture.home_goals}:{fixture.away_goals}</span>
                        <span className={`badge ${result.className}`} title={result.label}>
                          {result.code}
                        </span>
                      </>
                    )}
                    {fixture.live && <span className="pill">Uživo</span>}
                    {!result && fixture.round === nextRound && <span className="pill">Sledeća</span>}
                    {!result && !fixture.live && fixture.round !== nextRound && <span className="muted-text">–</span>}
                  </span>
                </li>
              );
            })}
          </ul>
        </section>

        <section className="card schedule-side">
          {nextRound ? (
            <>
              <h2>{nextRound}. kolo</h2>
              <p className="muted-text">Sve utakmice sledećeg kola</p>
              <ul className="round-list">
                {roundFixtures.map((fixture) => (
                  <li key={fixture.id}>
                    <span className="round-home"><TeamName club={fixture.home_club} clubId={clubId} /></span>
                    <span className="muted-text">vs</span>
                    <span className="round-away"><TeamName club={fixture.away_club} clubId={clubId} /></span>
                  </li>
                ))}
              </ul>
            </>
          ) : (
            <>
              <h2>Sezona je završena</h2>
              <p className="muted-text">Novu sezonu pokreni sa početne strane.</p>
            </>
          )}
        </section>
      </div>
    </>
  );
}