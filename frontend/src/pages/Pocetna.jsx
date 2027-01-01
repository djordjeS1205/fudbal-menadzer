import { useEffect, useState } from "react";
import { Link, useOutletContext } from "react-router-dom";
import { api } from "../api/client";
import { useAuth } from "../auth/AuthContext";
import Teren from "../components/Teren";
import "./Pocetna.css";

const POSITIONS = ["GK", "DF", "MF", "FW"];

function SastavCard({ club }) {
  if (!club) {
    return <section className="card dash-card">Učitavanje...</section>;
  }

  const best = POSITIONS.map(
    (position) =>
      club.players
        .filter((p) => p.position === position)
        .sort((a, b) => b.rating - a.rating)[0]
  ).filter(Boolean);

  return (
    <section className="card dash-card">
      <div className="dash-card-head">
        <h2>Sastav</h2>
        <span>{club.players.length} igrača · prosek {club.average_rating}</span>
      </div>
      <ul className="dash-players">
        {best.map((player) => (
          <li key={player.id}>
            <span className="dash-pos">{player.position}</span>
            <span className="dash-name">{player.first_name} {player.last_name}</span>
            <span className="dash-rating">{player.rating}</span>
          </li>
        ))}
      </ul>
      <Link to="/sastav" className="dash-link">Ceo kadar →</Link>
    </section>
  );
}

function TimCard({ lineup, kit }) {
  if (!lineup) {
    return <section className="card dash-card">Učitavanje...</section>;
  }

  return (
    <section className="card dash-card">
      <div className="dash-card-head">
        <h2>Tim</h2>
        <span>{lineup.automatic ? "Automatska postava" : `Formacija ${lineup.formation}`}</span>
      </div>
      <Teren players={lineup.players} kit={kit} />
      <p className="dash-note">
        {lineup.automatic
          ? "Postava nije podešena, pa igra najbolja petorka po oceni."
          : "Postava je sačuvana i važi za sledeću utakmicu."}
      </p>
      <Link to="/tim" className="btn btn-outline-lime dash-bottom">
      Postava
      </Link>
    </section>
  );
}

function UtakmicaCard({ season, fixture, clubId }) {
  let content;

  if (season === null) {
    content = <p className="dash-note">Sezona još nije počela.</p>;
  } else if (!fixture) {
    content = <p className="dash-note">Nema više utakmica u ovoj sezoni.</p>;
  } else {
    const home = fixture.home_club.id === clubId;
    content = (
      <>
        <p className="dash-note">{fixture.round}. kolo · {home ? "domaćin" : "gost"}</p>
        <div className="dash-match">
          <span>{fixture.home_club.name}</span>
          <span className="dash-vs">VS</span>
          <span>{fixture.away_club.name}</span>
          <span className="dash-match-info">2 × 2 minuta · uživo</span>
        </div>
      </>
    );
  }

  return (
    <section className="card dash-card dash-highlight">
      <div className="dash-card-head">
        <h2>Utakmica</h2>
      </div>
      {content}
      <Link to="/utakmica" className="btn btn-primary dash-bottom dash-play">
      {fixture?.live || localStorage.getItem("fm_live_match") ? "Nastavi utakmicu" : "Igraj utakmicu"}
      </Link>
    </section>
  );
}

export default function Pocetna() {
  const { manager } = useAuth();
  const { season, reloadSeason } = useOutletContext();
  const [club, setClub] = useState(null);
  const [lineup, setLineup] = useState(null);
  const [standings, setStandings] = useState([]);
  const [fixtures, setFixtures] = useState([]);
  const [error, setError] = useState("");
  const [starting, setStarting] = useState(false);

  useEffect(() => {
    Promise.all([api("/me/club"), api("/me/lineup")])
      .then(([clubData, lineupData]) => {
        setClub(clubData);
        setLineup(lineupData);
      })
      .catch((err) => setError(err.message));
  }, []);

  useEffect(() => {
    if (!season) {
      return;
    }
    Promise.all([api("/seasons/current/standings"), api("/me/fixtures")])
      .then(([standingsData, fixturesData]) => {
        setStandings(standingsData);
        setFixtures(fixturesData);
      })
      .catch((err) => setError(err.message));
  }, [season]);

  async function startSeason() {
    setStarting(true);
    setError("");
    try {
      await api("/seasons", { method: "POST" });
      await reloadSeason();
    } catch (err) {
      setError(err.message);
    } finally {
      setStarting(false);
    }
  }

  const myRow = standings.find((row) => row.club.id === manager.club.id);
  const nextFixture = fixtures.find((fixture) => !fixture.played);

  return (
    <>
      <div className="dash-top">
        <div>
          <p className="dash-eyebrow">Tvoj klub</p>
          <h1 className="page-title">{manager.club.name}</h1>
        </div>
        {myRow && (
          <div className="dash-stats">
            <div className="dash-stat">
              <strong className="lime">{myRow.position}.</strong>
              <span>mesto</span>
            </div>
            <div className="dash-stat">
              <strong>{myRow.points}</strong>
              <span>bodova</span>
            </div>
          </div>
        )}
      </div>

      {error && <p className="form-error dash-error" role="alert">{error}</p>}

      {season === null && (
        <div className="card dash-start">
          <p>Sezona još nije pokrenuta.</p>
          <button type="button" className="btn btn-primary" onClick={startSeason} disabled={starting}>
            {starting ? "Pokrećem..." : "Pokreni sezonu"}
          </button>
        </div>
      )}

      <div className="dash-grid">
        <SastavCard club={club} />
        <TimCard lineup={lineup} kit={club?.kit} />
        <UtakmicaCard season={season} fixture={nextFixture} clubId={manager.club.id} />
      </div>
    </>
  );
}