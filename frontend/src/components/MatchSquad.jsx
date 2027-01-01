import { useState } from "react";
import FitnessBar from "./FitnessBar";
import PlaceMark from "./PlaceMark";
import { shownRatingAt } from "../match/lineup";
import { MAX_SUBSTITUTIONS, benchFor, substitutionsUsed, teamAt } from "../match/squad";
import "./MatchSquad.css";

export default function MatchSquad({ match, side, squad, clock, excludedSlot, busy, onChange }) {
  const [openSlot, setOpenSlot] = useState(null);
  const [message, setMessage] = useState("");
  const team = teamAt(match, side, clock);
  const left = MAX_SUBSTITUTIONS - substitutionsUsed(match, side);

  function toggle(player) {
    setMessage("");
    if (openSlot === player.slot) {
      setOpenSlot(null);
    } else if (excludedSlot === player.slot) {
      setOpenSlot(null);
      setMessage("Isključen igrač ne može da se zameni.");
    } else if (!player.waiting && left <= 0) {
      setOpenSlot(null);
      setMessage("Iskoristio si sve tri izmene.");
    } else {
      setOpenSlot(player.slot);
    }
  }

  async function choose(player, entering) {
    if (await onChange(player.player_id, entering?.id ?? null)) {
      setOpenSlot(null);
    }
  }

  return (
    <div className="ms">
      <ul className="ms-team">
        {team.map((player) => (
          <li key={player.slot}>
            <button
              type="button"
              className={openSlot === player.slot ? "ms-row open" : "ms-row"}
              aria-expanded={openSlot === player.slot}
              onClick={() => toggle(player)}
            >
              <span className="ms-place">{player.position}</span>
              <span className="ms-name">
                {player.last_name}
                {player.waiting && <span className="ms-waiting"> → {player.waiting.last_name}</span>}
              </span>
              <FitnessBar value={player.fitness} />
              <strong className="ms-rating">{shownRatingAt(player, player.position)}</strong>
            </button>
            {openSlot === player.slot && (
              <div className="ms-pick">
                {player.waiting && (
                  <button type="button" className="ms-row ms-cancel" disabled={busy} onClick={() => choose(player, null)}>
                    Otkaži izmenu
                  </button>
                )}
                {benchFor(match, side, squad, player.position).map((option) => (
                  <button
                    key={option.id}
                    type="button"
                    className="ms-row"
                    disabled={busy}
                    onClick={() => choose(player, option)}
                  >
                    <span className="ms-place">{option.position}</span>
                    <PlaceMark position={option.position} place={player.position} />
                    <span className="ms-name">{option.last_name}</span>
                    <FitnessBar value={option.fitness} />
                    <strong className="ms-rating">{shownRatingAt(option, player.position)}</strong>
                  </button>
                ))}
              </div>
            )}
          </li>
        ))}
      </ul>
      <p className="ms-note" aria-live="polite">
        {message || `Izmene ${MAX_SUBSTITUTIONS - left}/${MAX_SUBSTITUTIONS} · klikni igrača, zamena ulazi na prvom prekidu`}
      </p>
    </div>
  );
}
