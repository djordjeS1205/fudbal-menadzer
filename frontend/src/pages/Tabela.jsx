import { useEffect, useState } from "react";
import { useOutletContext } from "react-router-dom";
import { api } from "../api/client";
import { useAuth } from "../auth/AuthContext";

function subtitle(season) {
  const played = season.finished ? season.total_rounds : season.current_round - 1;
  if (season.finished) {
    return `Sezona ${season.year} · konačan poredak`;
  }
  if (played === 0) {
    return `Sezona ${season.year} · još nije odigrano nijedno kolo`;
  }
  return `Sezona ${season.year} · posle ${played}. kola`;
}

export default function Tabela() {
  const { manager } = useAuth();
  const { season } = useOutletContext();
  const [rows, setRows] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!season) {
      return;
    }
    api("/seasons/current/standings")
      .then(setRows)
      .catch((err) => setError(err.message));
  }, [season]);

  if (season === null) {
    return (
      <>
        <h1 className="page-title">Tabela</h1>
        <p className="page-subtitle">Sezona još nije pokrenuta. Pokreni je sa početne strane.</p>
      </>
    );
  }
  if (error) {
    return <p className="form-error" role="alert">{error}</p>;
  }
  if (!season || !rows) {
    return <p className="page-subtitle">Učitavanje tabele...</p>;
  }

  return (
    <>
      <h1 className="page-title">Tabela</h1>
      <p className="page-subtitle">{subtitle(season)}</p>

      <div className="card table-card">
        <table className="data-table">
          <thead>
            <tr>
              <th className="center">#</th>
              <th>Klub</th>
              <th className="center">U</th>
              <th className="center">P</th>
              <th className="center">N</th>
              <th className="center">I</th>
              <th className="center">Golovi</th>
              <th className="center">GR</th>
              <th className="center">Bod</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => {
              const mine = row.club.id === manager.club.id;
              const difference = row.goal_difference > 0 ? `+${row.goal_difference}` : row.goal_difference;
              return (
                <tr key={row.club.id} className={mine ? "mine" : undefined}>
                  <td className="center muted-text">{row.position}</td>
                  <td className={mine ? "strong" : undefined}>
                    {row.club.name} {mine && <span className="lime strong">·</span>}
                  </td>
                  <td className="center">{row.played}</td>
                  <td className="center">{row.wins}</td>
                  <td className="center">{row.draws}</td>
                  <td className="center">{row.losses}</td>
                  <td className="center soft">{row.goals_for}:{row.goals_against}</td>
                  <td className="center soft">{difference}</td>
                  <td className="center lime strong">{row.points}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <p className="muted-text" style={{ marginTop: 16 }}>
        U – utakmice, P – pobede, N – nerešeno, I – porazi, GR – gol razlika. Pobeda 3 boda, nerešeno 1.
      </p>
    </>
  );
}