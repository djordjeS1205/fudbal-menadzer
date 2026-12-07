import "./AuthLayout.css";

export default function AuthLayout({ text, children }) {
  return (
    <main className="auth">
      <section className="auth-brand">
        <div className="auth-lines" aria-hidden="true"></div>
        <div className="auth-logo">
          <span className="auth-badge">FM</span>
          <span className="auth-name">Fudbal menadžer</span>
        </div>
        <h1 className="auth-headline">
          Mali fudbal.<br />Tvoj klub.<br /><span>Tvoja taktika.</span>
        </h1>
        <p className="auth-text">{text}</p>
      </section>
      <section className="auth-panel">{children}</section>
    </main>
  );
}