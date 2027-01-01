import { placeMark, placeTitle } from "../match/lineup";
import "./PlaceMark.css";

export default function PlaceMark({ position, place }) {
  const mark = place ? placeMark(position, place) : null;
  if (!mark) {
    return null;
  }
  const title = placeTitle(position, place);
  return (
    <span className={`place-mark ${mark}`} role="img" aria-label={title} title={title}>
      !
    </span>
  );
}
