import { useEffect, useState } from "react";
import { api } from "../api/client";
import FitnessBar from "../components/FitnessBar";
import PlaceMark from "../components/PlaceMark";
import Teren from "../components/Teren";
import { applyFormation, canPlay, canSwap, placeOf, shownRatingAt, swapPlayers } from "../match/lineup";
import { MENTALITIES, mentalityLabel } from "../match/mentality";
import "./Tim.css";

const POSITIONS = ["GK", "DF", "MF", "FW"];
const POSITION_NAMES = { GK: "Golmani", DF: "Odbrana", MF: "Sredina", FW: "Napad" };

function requirementsOf(formations, name) {
  return formations.find((f) => f.name === name)?.requirements ?? {};
}

function keyOf(formation, lineup, mentality) {
  const places = lineup.map((entry) => `${entry.id}${entry.position}`).sort();
  return `${mentality}:${formation}:${places.join(",")}`;
}

function describe(requirements) {
  return ["DF", "MF", "FW"]
    .filter((position) => requirements[position])
    .map((position) => `${requirements[position]} ${position}`)
    .join(" · ");
}

function Panel({ title, summary, open, onToggle, className, children }) {
  return (
    <section className={`card tim-panel ${className} ${open ? "open" : ""}`}>
      <h2 className="tim-panel-title">{title}</h2>
      <button type="button" className="tim-panel-toggle" aria-expanded={open} onClick={onToggle}>
        <span>{title}</span>
        <span className="muted-text">{summary}</span>
        <span className="tim-arrow" aria-hidden="true">▾</span>
      </button>
      <div className="tim-panel-body">{children}</div>
    </section>
  );
}

export default function Tim() {
  const [formations, setFormations] = useState([]);
  const [squad, setSquad] = useState([]);
  const [kit, setKit] = useState(null);
  const [formation, setFormation] = useState("2-1-1");
  const [lineup, setLineup] = useState([]);
  const [mentality, setMentality] = useState("control");
  const [savedKey, setSavedKey] = useState("");
  const [selectedId, setSelectedId] = useState(null);
  const [openPanel, setOpenPanel] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [hint, setHint] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([api("/formations"), api("/me/club"), api("/me/lineup")])
      .then(([formationsData, club, saved]) => {
        const startFormation = saved.formation ?? "2-1-1";
        const places = saved.players.map((p) => ({ id: p.id, position: p.lineup_position }));

        setFormations(formationsData);
        setSquad(club.players);
        setKit(club.kit);
        setFormation(startFormation);
        setLineup(places);
        setMentality(saved.mentality);
        if (!saved.automatic) {
          setSavedKey(keyOf(startFormation, places, saved.mentality));
        }
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <p className="page-subtitle">Učitavanje tima...</p>;
  }

  const requirements = requirementsOf(formations, formation);
  const starters = lineup.map((entry) => {
    const player = squad.find((p) => p.id === entry.id);
    return { ...player, lineup_position: entry.position, lineup_rating: shownRatingAt(player, entry.position) };
  });
  const selected = squad.find((p) => p.id === selectedId) ?? null;
  const selectedPlace = selected ? placeOf(lineup, selected.id) : null;
  const highlightedIds = selected
    ? squad.filter((p) => canSwap(lineup, selected, p)).map((p) => p.id)
    : [];

  const valid = POSITIONS.every(
    (position) => starters.filter((p) => p.lineup_position === position).length === (requirements[position] ?? 0)
  );
  const dirty = keyOf(formation, lineup, mentality) !== savedKey;
  const average = starters.length
    ? (starters.reduce((sum, p) => sum + p.lineup_rating, 0) / starters.length).toFixed(1)
    : "–";

  function togglePanel(name) {
    setOpenPanel(openPanel === name ? null : name);
  }

  function handlePlayerClick(player) {
    setHint("");

    if (selected && highlightedIds.includes(player.id)) {
      setLineup(swapPlayers(lineup, selected.id, player.id));
      setSelectedId(null);
      return;
    }

    if (player.id === selectedId) {
      setSelectedId(null);
      return;
    }

    setSelectedId(player.id);
    if (placeOf(lineup, player.id)) {
      setOpenPanel("sastav");
    }
    if (!squad.some((p) => canSwap(lineup, player, p))) {
      setHint("Nema igrača za ovu zamenu.");
    }
  }

  function changeFormation(name) {
    setFormation(name);
    setLineup(applyFormation(squad, lineup, requirementsOf(formations, name)));
    setSelectedId(null);
    setHint("");
    setOpenPanel(null);
  }

  function changeMentality(value) {
    setMentality(value);
    setHint("");
    setOpenPanel(null);
  }

  async function save() {
    setSaving(true);
    setError("");
    setHint("");
    try {
      await api("/me/lineup", { method: "PUT", body: { formation, players: lineup, mentality } });
      setSavedKey(keyOf(formation, lineup, mentality));
      setHint("Postava i taktika su sačuvane.");
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  let status = "Klikni igrača na terenu ili na spisku da napraviš izmenu.";
  if (hint) {
    status = hint;
  } else if (!valid) {
    status = "Nema dovoljno igrača za ovu formaciju.";
  } else if (selected) {
    status = `Izabran: ${selected.first_name} ${selected.last_name}. Klikni osvetljenog igrača za zamenu.`;
  }

  let saveLabel = "Sačuvaj postavu";
  if (saving) {
    saveLabel = "Čuvam...";
  } else if (!dirty) {
    saveLabel = "Sačuvano";
  }

  return (
    <>
      <h1 className="page-title">Tim</h1>
      <p className="page-subtitle">Izaberi formaciju, petorku i taktiku za sledeću utakmicu.</p>

      {error && <p className="form-error tim-error" role="alert">{error}</p>}

      <div className="tim">
        <Panel
          title="Sastav"
          summary={`${squad.length} igrača`}
          open={openPanel === "sastav"}
          onToggle={() => togglePanel("sastav")}
          className="tim-left"
        >
          {POSITIONS.map((position) => (
            <div key={position} className="tim-group">
              <h3>{POSITION_NAMES[position]}</h3>
              <ul>
                {squad
                  .filter((p) => p.position === position)
                  .map((player) => {
                    const place = placeOf(lineup, player.id);
                    const offeredPlace =
                      !place && highlightedIds.includes(player.id) && canPlay(player.position, selectedPlace)
                        ? selectedPlace
                        : null;
                    const classes = ["tim-player"];
                    if (place) {
                      classes.push("starter");
                    }
                    if (player.id === selectedId) {
                      classes.push("selected");
                    }
                    if (highlightedIds.includes(player.id)) {
                      classes.push("glow");
                    }
                    return (
                      <li key={player.id}>
                        <button
                          type="button"
                          className={classes.join(" ")}
                          aria-pressed={player.id === selectedId}
                          onClick={() => handlePlayerClick(player)}
                        >
                          <span className="tim-name" title={`${player.first_name} ${player.last_name}`}>{player.last_name}</span>
                          <PlaceMark position={player.position} place={place ?? offeredPlace} />
                          {place && (
                            <span className="tim-badge" title={`U postavi: ${place}`}>{place}</span>
                          )}
                          <FitnessBar value={player.fitness} />
                          <span className="tim-rating">{player.rating}</span>
                        </button>
                      </li>
                    );
                  })}
              </ul>
            </div>
          ))}
        </Panel>

        <section className="tim-center">
          <Teren
            players={starters}
            kit={kit}
            large
            selectedId={selectedId}
            highlightedIds={highlightedIds}
            onPlayerClick={handlePlayerClick}
          />
          <p className="tim-status" role="status">{status}</p>
          <div className="tim-bar">
            <span className="muted-text">
              Formacija <strong>{formation}</strong> · taktika <strong>{mentalityLabel(mentality)}</strong> · prosek petorke <strong>{average}</strong>
            </span>
            <button
              type="button"
              className="btn btn-primary"
              onClick={save}
              disabled={!valid || !dirty || saving}
            >
              {saveLabel}
            </button>
          </div>
        </section>

        <div className="tim-side">
          <Panel
            title="Formacija"
            summary={formation}
            open={openPanel === "formacija"}
            onToggle={() => togglePanel("formacija")}
            className="tim-right"
          >
            <ul className="tim-formations">
              {formations.map((item) => (
                <li key={item.name}>
                  <button
                    type="button"
                    className={formation === item.name ? "tim-formation active" : "tim-formation"}
                    aria-pressed={formation === item.name}
                    onClick={() => changeFormation(item.name)}
                  >
                    <strong>{item.name}</strong>
                    <span>{describe(item.requirements)}</span>
                  </button>
                </li>
              ))}
            </ul>
          </Panel>

          <Panel
            title="Taktika"
            summary={mentalityLabel(mentality)}
            open={openPanel === "taktika"}
            onToggle={() => togglePanel("taktika")}
            className="tim-right"
          >
            <ul className="tim-formations">
              {MENTALITIES.map((item) => (
                <li key={item.value}>
                  <button
                    type="button"
                    className={mentality === item.value ? "tim-formation active" : "tim-formation"}
                    aria-pressed={mentality === item.value}
                    onClick={() => changeMentality(item.value)}
                  >
                    <strong>{item.label}</strong>
                    <span>{item.description}</span>
                  </button>
                </li>
              ))}
            </ul>
          </Panel>
        </div>
      </div>
    </>
  );
}