import "./MatchPitch.css";

export default function MatchPitch({ frame, mySide, names, kits }) {
  const carrierPoint = frame.carrier ? frame.players[frame.carrier.side][frame.carrier.slot] : null;
  const carrierName = frame.carrier ? names[frame.carrier.side][frame.carrier.slot] : "";

  return (
    <div className="match-pitch" aria-hidden="true">
      <div className="mp-line" />
      <div className="mp-circle" />
      <div className="mp-area left" />
      <div className="mp-area right" />
      <div className="mp-goal left" />
      <div className="mp-goal right" />
      <div className="mp-bench">BENCH</div>
      {["home", "away"].map((side) =>
        frame.players[side].map((point, slot) => {
          const classes = ["mp-player", side === mySide ? "mine" : "rival"];
          if (slot === 0) {
            classes.push("keeper");
          }
          if (frame.excluded[side] === slot) {
            classes.push("out");
          }
          return (
            <span
              key={`${side}-${slot}`}
              className={classes.join(" ")}
              style={{
                left: `${point.x}%`,
                top: `${point.y}%`,
                background: slot === 0 ? undefined : kits[side],
              }}
            />
          );
        })
      )}

      {frame.leaving.map((point) => (
        <span
          key={`leaving-${point.side}-${point.slot}`}
          className={["mp-player leaving", point.side === mySide ? "mine" : "rival", point.slot === 0 ? "keeper" : ""].join(" ")}
          style={{
            left: `${point.x}%`,
            top: `${point.y}%`,
            background: point.slot === 0 ? undefined : kits[point.side],
          }}
        />
      ))}

      <span className="mp-ball" style={{ left: `${frame.ball.x}%`, top: `${frame.ball.y}%` }} />

      {carrierPoint && (
        <span
          className={carrierPoint.y > 85 ? "mp-name above" : "mp-name"}
          style={{ left: `${carrierPoint.x}%`, top: `${carrierPoint.y}%` }}
        >
          {carrierName}
        </span>
      )}

      {frame.goalSide && (
        <div className={frame.goalSide === "home" ? "mp-flash right" : "mp-flash left"}>GOL!</div>
      )}
    </div>
  );
}