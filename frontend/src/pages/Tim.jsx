import { useEffect, useState } from "react";
import { api } from "../api/client";
import Teren from "../components/Teren";
import { MENTALITIES, mentalityLabel } from "../match/mentality";
import "./Tim.css";

const POSITIONS = ["GK", "DF", "MF", "FW"];
const POSITION_NAMES = { GK: "Golmani", DF: "Odbrana", MF: "Sredina", FW: "Napad" };

function byRating(a, b) {
  return b.rating - a.rating;
}

function requirementsOf(formations, name) {
  return formations.find((f) => f.name === name)?.requirements ?? {};
}

function applyFormation(squad, currentIds, requirements) {
  const result = [];
  POSITIONS.forEach((position) => {
    const need = requirements[position] ?? 0;
    const group = squad.filter((p) => p.position === position);
    const kept = group.filter((p) => currentIds.includes(p.id)).sort(byRating).slice(0, need);
    const fill = group.filter((p) => !kept.includes(p)).sort(byRating).slice(0, need - kept.length);
    result.push(...kept, ...fill);
  });
  return result.map((p) => p.id);
}

function keyOf(formation, ids, mentality) {
  return `${mentality}:${formation}:${[...ids].sort((a, b) => a - b).join(",")}`;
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
  const [lineupIds, setLineupIds] = useState([]);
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
      .then(([formationsData, club, lineup]) => {
        const startFormation = lineup.formation ?? "2-1-1";
        const currentIds = lineup.players.map((p) => p.id);
        const ids = lineup.automatic
          ? applyFormation(club.players, currentIds, requirementsOf(formationsData, startFormation))
          : currentIds;

        setFormations(formationsData);
        setSquad(club.players);
        setKit(club.kit);
        setFormation(startFormation);
        setLineupIds(ids);
        setMentality(lineup.mentality);
        if (!lineup.automatic) {
          setSavedKey(keyOf(startFormation, ids, lineup.mentality));
        }
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <p className="page-subtitle">Učitavanje tima...</p>;
  }

  const requirements = requirementsOf(formations, formation);
  const starters = squad.filter((p) => lineupIds.includes(p.id));
  const selected = squad.find((p) => p.id === selectedId) ?? null;
  const selectedIsStarter = selected ? lineupIds.includes(selected.id) : false;
  const highlightedIds = selected
    ? squad
        .filter(
          (p) =>
            p.position === selected.position &&
            p.id !== selected.id &&
            lineupIds.includes(p.id) !== selectedIsStarter
        )
        .map((p) => p.id)
    : [];

  const valid = POSITIONS.every(
    (position) => starters.filter((p) => p.position === position).length === (requirements[position] ?? 0)
  );
  const dirty = keyOf(formation, lineupIds, mentality) !== savedKey;
  const average = starters.length
    ? (starters.reduce((sum, p) => sum + p.rating, 0) / starters.length).toFixed(1)
    : "–";

  function togglePanel(name) {
    setOpenPanel(openPanel === name ? null : name);
  }

  function handlePlayerClick(player) {
    setHint("");

    if (selected && highlightedIds.includes(player.id)) {
      const starterId = selectedIsStarter ? selected.id : player.id;
      const benchId = selectedIsStarter ? player.id : selected.id;
      setLineupIds(lineupIds.map((id) => (id === starterId ? benchId : id)));
      setSelectedId(null);
      return;
    }

    if (player.id === selectedId) {
      setSelectedId(null);
      return;
    }

    const isStarter = lineupIds.includes(player.id);
    const candidates = squad.filter(
      (p) => p.position === player.position && p.id !== player.id && lineupIds.includes(p.id) !== isStarter
    );

    setSelectedId(player.id);
    if (isStarter) {
      setOpenPanel("sastav");
    }
    if (candidates.length === 0) {
      setHint(
        isStarter
          ? `Nema rezervi na poziciji ${player.position}.`
          : `Formacija ${formation} nema mesto za poziciju ${player.position}.`
      );
    }
  }

  function changeFormation(name) {
    setFormation(name);
    setLineupIds(applyFormation(squad, lineupIds, requirementsOf(formations, name)));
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
      await api("/me/lineup", { method: "PUT", body: { formation, player_ids: lineupIds, mentality } });
      setSavedKey(keyOf(formation, lineupIds, mentality));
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
                    const starter = lineupIds.includes(player.id);
                    const classes = ["tim-player"];
                    if (starter) {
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
                          <span className="tim-name">{player.first_name} {player.last_name}</span>
                          {starter && <span className="tim-badge">U postavi</span>}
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