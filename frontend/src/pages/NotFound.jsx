import { Link } from "react-router-dom";

export default function NotFound() {
  return (
    <main className="page">
      <h1 className="page-title">Stranica ne postoji</h1>
      <Link to="/">Nazad na početnu</Link>
    </main>
  );
}