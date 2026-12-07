import { useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import AuthLayout from "../components/AuthLayout";

export default function Prijava() {
  const { login } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSending(true);
    try {
      await login(username.trim(), password);
    } catch (err) {
      setError(err.message);
      setSending(false);
    }
  }

  return (
    <AuthLayout text="Sastavi petorku, izaberi formaciju i vodi klub kroz sezonu od 18 kola. Svaka utakmica traje 4 minuta i gledaš je uživo.">
      <form className="auth-form" onSubmit={handleSubmit}>
        <div>
          <h2 className="auth-title">Prijava</h2>
          <p className="auth-lead">Dobro došao nazad, menadžeru.</p>
        </div>

        <label className="field">
          Korisničko ime
          <input
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            autoComplete="username"
            required
          />
        </label>

        <label className="field">
          Lozinka
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="current-password"
            required
          />
        </label>

        {error && <p className="form-error" role="alert">{error}</p>}

        <button type="submit" className="btn btn-primary auth-submit" disabled={sending}>
          {sending ? "Prijavljivanje..." : "Prijavi se"}
        </button>

        <p className="auth-switch">
          Nemaš nalog? <Link to="/registracija">Registruj se</Link>
        </p>
      </form>
    </AuthLayout>
  );
}