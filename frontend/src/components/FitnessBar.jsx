import "./FitnessBar.css";

function level(value) {
  if (value >= 75) {
    return "high";
  }
  return value >= 50 ? "medium" : "low";
}

export default function FitnessBar({ value }) {
  const shown = Math.round(value);
  return (
    <span className={`fitness ${level(shown)}`} role="img" aria-label={`Fitnes ${shown}`} title={`Fitnes ${shown}`}>
      <span className="fitness-track">
        <span className="fitness-fill" style={{ width: `${shown}%` }} />
      </span>
      <span className="fitness-value">{shown}</span>
    </span>
  );
}
