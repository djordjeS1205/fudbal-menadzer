import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";
import { useAuth } from "../auth/AuthContext";
import { kitStyle } from "../match/kits";
import "./IzborKluba.css";

export default function IzborKluba() {
  const { manager, logout, refresh } = useAuth();
  const navigate = useNavigate();
  const [clubs, setClubs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [takingId, setTakingId] = useState(null);

  async function loadClubs() {
    setLoading(true);
    try {
      setClubs(await api("/clubs/free"));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadClubs();
  }, []);

  async function takeClub(club) {
    setError("");
    setTakingId(club.id);
    try {
      await api("/me/club", { method: "POST", body: { club_id: club.id } });
      await refresh();
    } catch (err) {
      setError(err.message);
      setTakingId(null);
      loadClubs();
    }
  }

  function handleLogout() {
    logout();
    navigate("/prijava");
  }

  return (
    <>
      <header className="header">
        <span className="header-name">Fudbal menadžer</span>
        <div className="header-user">
          <span className="header-username">{manager?.username}</span>
          <button type="button" className="btn btn-outline" onClick={handleLogout}>
            Odjava
          </button>
        </div>
      </header>

      <main className="page">
        <h1 className="page-title">Izaberi svoj klub</h1>
        <p className="page-subtitle">
          Slobodni klubovi u Prvoj ligi. Izbor je konačan: klubom upravljaš do kraja igre.
        </p>

        {error && <p className="form-error club-error" role="alert">{error}</p>}

        {loading && <p className="page-subtitle">Učitavanje klubova...</p>}

        {!loading && clubs.length === 0 && (
          <p className="page-subtitle">Trenutno nema slobodnih klubova.</p>
        )}

        {!loading && clubs.length > 0 && (
          <div className="club-grid">
            {clubs.map((club) => (
              <section key={club.id} className="card club-card">
                <div className="club-head">
                  <span className="club-badge" style={kitStyle(club.kit)}>{club.short_name}</span>
                  <h2 className="club-name">{club.name}</h2>
                </div>

                <div className="club-stat">
                  <span>Prosek ocena</span>
                  <strong>{club.average_rating}</strong>
                </div>

                <div className="club-bar">
                  <div style={{ width: `${(club.average_rating / 20) * 100}%` }} />
                </div>

                <button
                  type="button"
                  className="btn btn-outline-lime"
                  disabled={takingId !== null}
                  onClick={() => takeClub(club)}
                >
                  {takingId === club.id ? "Preuzimam..." : "Preuzmi klub"}
                </button>
              </section>
            ))}
          </div>
        )}
      </main>
    </>
  );
}