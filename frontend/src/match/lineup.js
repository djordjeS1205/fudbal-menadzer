const LINES = { DF: 0, MF: 1, FW: 2 };
const PENALTIES = [0, 3, 5];
const MARKS = [null, "yellow", "red"];
const PLACES = ["GK", "DF", "MF", "FW"];
const BASE_SHARE = 0.7;

function lineDistance(position, place) {
  return position === place ? 0 : Math.abs(LINES[position] - LINES[place]);
}

export function canPlay(position, place) {
  return (position === "GK") === (place === "GK");
}

export function ratingAt(player, place) {
  const penalty = PENALTIES[lineDistance(player.position, place)];
  return penalty ? Math.max(1, player.rating - penalty) : player.rating;
}

export function currentRatingAt(player, place) {
  const share = BASE_SHARE + ((1 - BASE_SHARE) * (player.fitness ?? 100)) / 100;
  return ratingAt(player, place) * share;
}

export function shownRatingAt(player, place) {
  return Math.max(1, Math.floor(currentRatingAt(player, place) + 0.5));
}

export function placeMark(position, place) {
  return MARKS[lineDistance(position, place)];
}

export function placeTitle(position, place) {
  const penalty = PENALTIES[lineDistance(position, place)];
  return penalty ? `${position} na mestu ${place}, ocena −${penalty}` : undefined;
}

export function placeOf(lineup, id) {
  return lineup.find((entry) => entry.id === id)?.position ?? null;
}

export function canSwap(lineup, first, second) {
  const firstPlace = placeOf(lineup, first.id);
  const secondPlace = placeOf(lineup, second.id);
  return (
    first.id !== second.id &&
    firstPlace !== secondPlace &&
    (!firstPlace || canPlay(second.position, firstPlace)) &&
    (!secondPlace || canPlay(first.position, secondPlace))
  );
}

export function swapPlayers(lineup, firstId, secondId) {
  const swapped = { [firstId]: secondId, [secondId]: firstId };
  return lineup.map((entry) => ({ ...entry, id: swapped[entry.id] ?? entry.id }));
}

export function applyFormation(squad, lineup, requirements) {
  const byRating = [...squad].sort(
    (a, b) => currentRatingAt(b, b.position) - currentRatingAt(a, a.position)
  );
  const result = [];
  const missing = [];
  PLACES.forEach((place) => {
    const need = requirements[place] ?? 0;
    const group = byRating.filter((player) => player.position === place);
    const kept = group.filter((player) => placeOf(lineup, player.id)).slice(0, need);
    const fill = group.filter((player) => !kept.includes(player)).slice(0, need - kept.length);
    [...kept, ...fill].forEach((player) => result.push({ id: player.id, position: place }));
    for (let i = kept.length + fill.length; i < need; i += 1) {
      missing.push(place);
    }
  });
  missing.forEach((place) => {
    const [best] = squad
      .filter((player) => canPlay(player.position, place) && !placeOf(result, player.id))
      .sort((a, b) => currentRatingAt(b, place) - currentRatingAt(a, place));
    if (best) {
      result.push({ id: best.id, position: place });
    }
  });
  return result;
}
