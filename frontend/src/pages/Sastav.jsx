import { useEffect, useState } from "react";
import { api } from "../api/client";
import FitnessBar from "../components/FitnessBar";
import "./Sastav.css";

const FILTERS = [
  { value: "ALL", label: "Svi" },
  { value: "GK", label: "Golmani" },
  { value: "DF", label: "Odbrana" },
  { value: "MF", label: "Sredina" },
  { value: "FW", label: "Napad" },
];

function age(birthDate) {
  const birth = new Date(birthDate);
  const now = new Date();
  const years = now.getFullYear() - birth.getFullYear();
  const beforeBirthday =
    now.getMonth() < birth.getMonth() ||
    (now.getMonth() === birth.getMonth() && now.getDate() < birth.getDate());
  return beforeBirthday ? years - 1 : years;
}

export default function Sastav() {
  const [club, setClub] = useState(null);
  const [lineup, setLineup] = useState(null);
  const [filter, setFilter] = useState("ALL");
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([api("/me/club"), api("/me/lineup")])
      .then(([clubData, lineupData]) => {
        setClub(clubData);
        setLineup(lineupData);
      })
      .catch((err) => setError(err.message));
  }, []);

  if (error) {
    return <p className="form-error" role="alert">{error}</p>;
  }
  if (!club || !lineup) {
    return <p className="page-subtitle">Učitavanje kadra...</p>;
  }

  const starterIds = new Set(lineup.players.map((p) => p.id));
  const players = filter === "ALL" ? club.players : club.players.filter((p) => p.position === filter);
  const formation = lineup.automatic ? "automatska postava" : `formacija ${lineup.formation}`;

  return (
    <>
      <h1 className="page-title">Sastav</h1>
      <p className="page-subtitle">
        {club.name} · {club.players.length} igrača · prosečna ocena {club.average_rating} · {formation}
      </p>

      <div className="chips">
        {FILTERS.map((item) => (
          <button
            key={item.value}
            type="button"
            className={filter === item.value ? "chip active" : "chip"}
            aria-pressed={filter === item.value}
            onClick={() => setFilter(item.value)}
          >
            {item.label}
          </button>
        ))}
      </div>

      <div className="card table-card">
        <table className="data-table">
          <thead>
            <tr>
              <th>Poz</th>
              <th>Igrač</th>
              <th>Godine</th>
              <th>Ocena</th>
              <th>Fitnes</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {players.map((player) => (
              <tr key={player.id}>
                <td className="lime strong">{player.position}</td>
                <td className="strong">{player.first_name} {player.last_name}</td>
                <td className="soft">{age(player.birth_date)}</td>
                <td>
                  <div className="rating">
                    <span>{player.rating}</span>
                    <div className="rating-bar">
                      <div style={{ width: `${player.rating * 5}%` }} />
                    </div>
                  </div>
                </td>
                <td><FitnessBar value={player.fitness} /></td>
                <td>
                  {starterIds.has(player.id)
                    ? <span className="pill">U postavi</span>
                    : <span className="muted-text">Rezerva</span>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}