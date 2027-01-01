import { useEffect, useState } from "react";
import { Outlet } from "react-router-dom";
import { api } from "../api/client";
import Header from "./Header";

export default function Layout() {
  const [season, setSeason] = useState(undefined);
  const [matchOn, setMatchOn] = useState(false);

  async function loadSeason() {
    try {
      setSeason(await api("/seasons/current"));
    } catch {
      setSeason(null);
    }
  }

  useEffect(() => {
    loadSeason();
  }, []);

  return (
    <>
      {!matchOn && <Header season={season} />}
      <main className={matchOn ? "page match-on" : "page"}>
        <Outlet context={{ season, reloadSeason: loadSeason, setMatchOn }} />
      </main>
    </>
  );
}