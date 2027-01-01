import { canPlay, currentRatingAt, placeMark } from "./lineup.js";

const MATCH_COSTS = { GK: 10, DF: 30, MF: 34.5, FW: 30 };
const MATCH_SECONDS = 240;
const EFFORT = { attack: 1.15, control: 1, defense: 0.9 };
export const MAX_SUBSTITUTIONS = 3;

function substitutionsOf(match, side) {
  return (match.substitutions ?? []).filter((entry) => entry.side === side);
}

function isDone(entry, clock) {
  return entry.second !== null && entry.second <= clock;
}

export function playerAt(match, side, slot, clock) {
  const starter = match[`${side}_lineup`].find((entry) => entry.slot === slot);
  return substitutionsOf(match, side)
    .filter((entry) => entry.slot === slot && isDone(entry, clock))
    .reduce((last, entry) => (!last.second || entry.second > last.second ? entry : last), starter);
}

export function fitnessAt(match, side, player, clock) {
  const changes = match.events.filter((e) => e.type === "mentality" && e.side === side);
  const start = player.second ?? 0;
  let mentality = match[`${side}_mentality`];
  let from = start;
  let spent = 0;
  [...changes, { second: clock, style: null }].forEach((change) => {
    const until = Math.min(change.second, clock);
    if (until > from) {
      spent += (until - from) * (EFFORT[mentality] ?? 1);
      from = until;
    }
    mentality = change.style;
  });
  return Math.max(0, player.fitness - (MATCH_COSTS[player.position] * spent) / MATCH_SECONDS);
}

export function namesAt(match, clock) {
  const names = {};
  ["home", "away"].forEach((side) => {
    names[side] = match[`${side}_lineup`].map((entry) => playerAt(match, side, entry.slot, clock).last_name);
  });
  return names;
}

export function teamAt(match, side, clock) {
  return match[`${side}_lineup`].map(({ slot }) => {
    const player = playerAt(match, side, slot, clock);
    const waiting = substitutionsOf(match, side).find((entry) => entry.slot === slot && !isDone(entry, clock));
    return { ...player, fitness: fitnessAt(match, side, player, clock), waiting: waiting ?? null };
  });
}

export function substitutionsUsed(match, side) {
  return substitutionsOf(match, side).length;
}

export function benchFor(match, side, squad, place) {
  const used = new Set([...match[`${side}_lineup`], ...substitutionsOf(match, side)].map((e) => e.player_id));
  return squad
    .filter((player) => !used.has(player.id) && canPlay(player.position, place))
    .sort(
      (a, b) =>
        Boolean(placeMark(a.position, place)) - Boolean(placeMark(b.position, place)) ||
        currentRatingAt(b, place) - currentRatingAt(a, place)
    );
}

export function substitutionFeed(match) {
  return (match.substitutions ?? [])
    .filter((entry) => entry.second !== null)
    .map((entry) => ({
      type: "substitution",
      side: entry.side,
      slot: entry.slot,
      time: entry.second,
      playerIn: entry.last_name,
      playerOut: playerAt(match, entry.side, entry.slot, entry.second - 0.01).last_name,
    }));
}
