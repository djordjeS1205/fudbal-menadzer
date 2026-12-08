import "./MatchPitch.css";

export default function MatchPitch({ frame, mySide }) {
  return (
    <div className="match-pitch" aria-hidden="true">
      <div className="mp-line" />
      <div className="mp-circle" />
      <div className="mp-area left" />
      <div className="mp-area right" />
      <div className="mp-goal left" />
      <div className="mp-goal right" />

      {["home", "away"].map((side) =>
        frame.players[side].map((point, slot) => {
          const classes = ["mp-player", side === mySide ? "mine" : "rival"];
          if (slot === 0) {
            classes.push("keeper");
          }
          if (frame.excluded[side] && slot === 4) {
            classes.push("out");
          }
          return (
            <span
              key={`${side}-${slot}`}
              className={classes.join(" ")}
              style={{ left: `${point.x}%`, top: `${point.y}%` }}
            />
          );
        })
      )}

      <span className="mp-ball" style={{ left: `${frame.ball.x}%`, top: `${frame.ball.y}%` }} />

      {frame.goalSide && (
        <div className={frame.goalSide === "home" ? "mp-flash right" : "mp-flash left"}>GOL!</div>
      )}
    </div>
  );
}