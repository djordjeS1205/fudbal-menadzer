import { useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import AuthLayout from "../components/AuthLayout";

function validate(username, password, repeat) {
  if (username.length < 3 || username.length > 50) {
    return "Korisničko ime mora imati od 3 do 50 znakova.";
  }
  if (password.length < 6) {
    return "Lozinka mora imati najmanje 6 znakova.";
  }
  if (password !== repeat) {
    return "Lozinke se ne poklapaju.";
  }
  return "";
}

export default function Registracija() {
  const { register } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [repeat, setRepeat] = useState("");
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    const problem = validate(username.trim(), password, repeat);
    if (problem) {
      setError(problem);
      return;
    }

    setError("");
    setSending(true);
    try {
      await register(username.trim(), password);
    } catch (err) {
      setError(err.message);
      setSending(false);
    }
  }

  return (
    <AuthLayout text="Napravi nalog i preuzmi jedan od slobodnih klubova u ligi. Ostale klubove vodi računar, a kasnije i drugi menadžeri.">
      <form className="auth-form" onSubmit={handleSubmit}>
        <div>
          <h2 className="auth-title">Registracija</h2>
          <p className="auth-lead">Za minut si na klupi.</p>
        </div>

        <label className="field">
          Korisničko ime
          <input
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            autoComplete="username"
            required
          />
          <span className="field-hint">Od 3 do 50 znakova</span>
        </label>

        <label className="field">
          Lozinka
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="new-password"
            required
          />
          <span className="field-hint">Najmanje 6 znakova</span>
        </label>

        <label className="field">
          Ponovi lozinku
          <input
            type="password"
            value={repeat}
            onChange={(e) => setRepeat(e.target.value)}
            autoComplete="new-password"
            required
          />
        </label>

        {error && <p className="form-error" role="alert">{error}</p>}

        <button type="submit" className="btn btn-primary auth-submit" disabled={sending}>
          {sending ? "Pravim nalog..." : "Napravi nalog"}
        </button>

        <p className="auth-switch">
          Već imaš nalog? <Link to="/prijava">Prijavi se</Link>
        </p>
      </form>
    </AuthLayout>
  );
}