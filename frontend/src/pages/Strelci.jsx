import { useEffect, useState } from "react";
import { useOutletContext } from "react-router-dom";
import { api } from "../api/client";
import { useAuth } from "../auth/AuthContext";

export default function Strelci() {
  const { manager } = useAuth();
  const { season } = useOutletContext();
  const [rows, setRows] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!season) {
      return;
    }
    api("/seasons/current/scorers")
      .then(setRows)
      .catch((err) => setError(err.message));
  }, [season]);

  if (season === null) {
    return (
      <>
        <h1 className="page-title">Strelci</h1>
        <p className="page-subtitle">Sezona još nije pokrenuta. Pokreni je sa početne strane.</p>
      </>
    );
  }
  if (error) {
    return <p className="form-error" role="alert">{error}</p>;
  }
  if (!season || !rows) {
    return <p className="page-subtitle">Učitavanje strelaca...</p>;
  }

  return (
    <>
      <h1 className="page-title">Strelci</h1>
      <p className="page-subtitle">Sezona {season.year} · najbolji strelci i asistenti lige</p>

      {rows.length === 0 ? (
        <p className="card muted-text">Još nema postignutih golova.</p>
      ) : (
        <div className="card table-card">
          <table className="data-table">
            <thead>
              <tr>
                <th className="center">#</th>
                <th>Igrač</th>
                <th>Klub</th>
                <th className="center">Golovi</th>
                <th className="center">Asistencije</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => {
                const mine = row.club.id === manager.club.id;
                return (
                  <tr key={row.player_id} className={mine ? "mine" : undefined}>
                    <td className="center muted-text">{row.position}</td>
                    <td className={mine ? "strong" : undefined}>{row.first_name} {row.last_name}</td>
                    <td className="soft">{row.club.name}</td>
                    <td className="center lime strong">{row.goals}</td>
                    <td className="center">{row.assists}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
