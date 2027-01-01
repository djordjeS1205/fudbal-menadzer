import { kitStyle } from "../match/kits";
import PlaceMark from "./PlaceMark";
import "./Teren.css";

const POSITION_X = { GK: 9, DF: 31, MF: 56, FW: 81 };
const POSITIONS = ["GK", "DF", "MF", "FW"];

export default function Teren({
  players,
  large = false,
  selectedId = null,
  highlightedIds = [],
  onPlayerClick,
  kit,
}) {
  const dots = [];
  POSITIONS.forEach((position) => {
    const group = players.filter((p) => p.lineup_position === position);
    group.forEach((player, index) => {
      dots.push({
        ...player,
        x: POSITION_X[position],
        y: ((index + 1) / (group.length + 1)) * 100,
      });
    });
  });

  return (
    <div className={large ? "teren teren-large" : "teren"} role="group" aria-label="Igrači na terenu">
      <div className="teren-line" />
      <div className="teren-circle" />
      {dots.map((player) => {
        const classes = ["teren-dot"];
        if (player.lineup_position === "GK") {
          classes.push("gk");
        }
        if (player.id === selectedId) {
          classes.push("selected");
        }
        if (highlightedIds.includes(player.id)) {
          classes.push("glow");
        }
        const dotStyle = player.lineup_position === "GK" ? undefined : kitStyle(kit);
        const style = { left: `${player.x}%`, top: `${player.y}%` };

        if (!onPlayerClick) {
          return (
            <span
              key={player.id}
              className={classes.join(" ")}
              style={{ ...style, ...dotStyle }}
              title={`${player.first_name} ${player.last_name} (${player.lineup_rating})`}
            />
          );
        }

        return (
          <button
            key={player.id}
            type="button"
            className="teren-player"
            style={style}
            aria-pressed={player.id === selectedId}
            aria-label={`${player.first_name} ${player.last_name}, ${player.lineup_position}, ocena ${player.lineup_rating}`}
            onClick={() => onPlayerClick(player)}
          >
            <span className={classes.join(" ")} style={dotStyle}>{player.lineup_rating}</span>
            <span className="teren-name">
              <PlaceMark position={player.position} place={player.lineup_position} />
              {player.last_name}
            </span>
          </button>
        );
      })}
    </div>
  );
}