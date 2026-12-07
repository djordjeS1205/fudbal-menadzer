import "./Teren.css";

const POSITION_X = { GK: 6, DF: 28, MF: 55, FW: 80 };
const POSITIONS = ["GK", "DF", "MF", "FW"];

export default function Teren({ players }) {
  const dots = [];
  POSITIONS.forEach((position) => {
    const group = players.filter((p) => p.position === position);
    group.forEach((player, index) => {
      dots.push({
        ...player,
        x: POSITION_X[position],
        y: ((index + 1) / (group.length + 1)) * 100,
      });
    });
  });

  return (
    <div className="teren" role="img" aria-label="Raspored igrača na terenu">
      <div className="teren-line" />
      <div className="teren-circle" />
      {dots.map((player) => (
        <span
          key={player.id}
          className={player.position === "GK" ? "teren-dot gk" : "teren-dot"}
          style={{ left: `${player.x}%`, top: `${player.y}%` }}
          title={`${player.first_name} ${player.last_name} (${player.rating})`}
        />
      ))}
    </div>
  );
}