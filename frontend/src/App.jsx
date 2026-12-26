import { Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import { GuestOnly, RequireAuth } from "./components/RouteGuards";
import IzborKluba from "./pages/IzborKluba";
import NotFound from "./pages/NotFound";
import Pocetna from "./pages/Pocetna";
import Prijava from "./pages/Prijava";
import Raspored from "./pages/Raspored";
import Registracija from "./pages/Registracija";
import Sastav from "./pages/Sastav";
import Strelci from "./pages/Strelci";
import Tabela from "./pages/Tabela";
import Tim from "./pages/Tim";
import Utakmica from "./pages/Utakmica";
export default function App() {
  return (
    <Routes>
      <Route path="/prijava" element={<GuestOnly><Prijava /></GuestOnly>} />
      <Route path="/registracija" element={<GuestOnly><Registracija /></GuestOnly>} />
      <Route path="/izbor-kluba" element={<RequireAuth club="none"><IzborKluba /></RequireAuth>} />

      <Route element={<RequireAuth><Layout /></RequireAuth>}>
        <Route path="/" element={<Pocetna />} />
        <Route path="/sastav" element={<Sastav />} />
        <Route path="/tabela" element={<Tabela />} />
        <Route path="/strelci" element={<Strelci />} />
        <Route path="/raspored" element={<Raspored />} />
        <Route path="/tim" element={<Tim />} />
        <Route path="/utakmica" element={<Utakmica />} />
      </Route>

      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}