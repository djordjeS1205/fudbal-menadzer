import { Link, NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import "./Header.css";

const LINKS = [
  { to: "/", label: "Početna" },
  { to: "/sastav", label: "Sastav" },
  { to: "/tim", label: "Tim" },
  { to: "/tabela", label: "Tabela" },
  { to: "/strelci", label: "Strelci" },
  { to: "/raspored", label: "Raspored" },
];

function seasonLabel(season) {
  if (!season) {
    return null;
  }
  if (season.finished) {
    return `Sezona ${season.year} · završena`;
  }
  return `Sezona ${season.year} · Kolo ${season.current_round}/${season.total_rounds}`;
}

export default function Header({ season }) {
  const { manager, logout } = useAuth();
  const navigate = useNavigate();
  const label = seasonLabel(season);

  function handleLogout() {
    logout();
    navigate("/prijava");
  }

  return (
    <header className="header">
      <Link to="/" className="header-logo">
        <span className="header-badge">FM</span>
        <span className="header-name">Fudbal menadžer</span>
      </Link>

      <nav aria-label="Glavni meni" className="header-nav">
        {LINKS.map((link) => (
          <NavLink
            key={link.to}
            to={link.to}
            end
            className={({ isActive }) => (isActive ? "nav-link active" : "nav-link")}
          >
            {link.label}
          </NavLink>
        ))}
      </nav>

      <div className="header-user">
        {label && <span>{label}</span>}
        <span className="header-username">{manager?.username}</span>
        <button type="button" className="btn btn-outline" onClick={handleLogout}>
          Odjava
        </button>
      </div>
    </header>
  );
}