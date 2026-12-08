export const MATCH_SECONDS = 240;
export const HALF_SECONDS = 120;
export const TICK_SECONDS = 5;
export const EXCLUSION_SECONDS = 15;

const BASE_X = { GK: 4, DF: 20, MF: 32, FW: 44 };
const ARRIVE = 0.6;
const SHOT_START = 3.0;
const SHOT_END = 3.7;

export const CHANCE_DELAY = SHOT_START;
export const GOAL_DELAY = SHOT_END;

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

function lerpPoint(from, to, t) {
  const k = clamp(t, 0, 1);
  return { x: from.x + (to.x - from.x) * k, y: from.y + (to.y - from.y) * k };
}

function buildFormation(lineup) {
  const groups = {};
  lineup.forEach((entry) => {
    groups[entry.position] = groups[entry.position] || [];
    groups[entry.position].push(entry);
  });

  const bySlot = [];
  lineup.forEach((entry) => {
    const group = groups[entry.position];
    const index = group.indexOf(entry);
    bySlot[entry.slot] = {
      x: BASE_X[entry.position],
      y: ((index + 1) / (group.length + 1)) * 100,
    };
  });
  return bySlot;
}

function pushCurve(local) {
  if (local <= 3) {
    return local / 3;
  }
  if (local <= 4.2) {
    return 1;
  }
  return clamp((TICK_SECONDS - local) / 0.8, 0, 1);
}

function playerPosition(team, slot, attacking, push, time) {
  const base = team.formation[slot];
  const keeper = slot === 0;
  let x = base.x;
  if (!keeper) {
    x += attacking ? 22 * push : -8 * push;
  }
  const wobble = keeper ? 0 : 3 * Math.sin(time * 1.1 + slot * 1.7);
  if (team.direction < 0) {
    x = 100 - x;
  }
  return { x: clamp(x, 2, 98), y: clamp(base.y + wobble, 6, 94) };
}

function positions(prepared, attack, local, time) {
  const push = pushCurve(local);
  const result = {};
  ["home", "away"].forEach((side) => {
    const team = prepared.teams[side];
    result[side] = team.formation.map((_, slot) =>
      playerPosition(team, slot, side === attack.side, push, time)
    );
  });
  return result;
}

function shotTarget(attack, players) {
  const toRight = attack.side === "home";
  const keeper = toRight ? players.away[0] : players.home[0];
  const spread = ((attack.second / TICK_SECONDS) % 5 - 2) * 5;

  if (attack.outcome === "goal") {
    return { x: toRight ? 99 : 1, y: 50 + spread };
  }
  if (attack.outcome === "saved") {
    return { x: keeper.x, y: keeper.y };
  }
  return { x: toRight ? 99.5 : 0.5, y: spread >= 0 ? 72 : 28 };
}

function ballInTick(attack, local, players, start) {
  const own = players[attack.side];
  const other = attack.side === "home" ? players.away : players.home;
  const holders = attack.path.map((slot) => own[slot]);

  if (local < ARRIVE) {
    return lerpPoint(start, holders[0], local / ARRIVE);
  }

  if (local < SHOT_START) {
    const span = (SHOT_START - ARRIVE) / holders.length;
    const position = (local - ARRIVE) / span;
    const index = Math.floor(position);
    if (index >= holders.length - 1) {
      return holders[holders.length - 1];
    }
    const travel = clamp((position - index - 0.4) / 0.6, 0, 1);
    return lerpPoint(holders[index], holders[index + 1], travel);
  }

  const last = holders[holders.length - 1];
  const target = attack.outcome === "lost" ? other[attack.slot] : shotTarget(attack, players);
  return lerpPoint(last, target, (local - SHOT_START) / (SHOT_END - SHOT_START));
}

export function prepareMatch(match) {
  if (!match.home_lineup?.length || !match.away_lineup?.length) {
    return null;
  }
  const attacks = match.events
    .filter((e) => e.type === "attack")
    .sort((a, b) => a.second - b.second);
  if (attacks.length === 0) {
    return null;
  }
  return {
    teams: {
      home: { formation: buildFormation(match.home_lineup), direction: 1 },
      away: { formation: buildFormation(match.away_lineup), direction: -1 },
    },
    attacks,
    exclusions: match.events.filter((e) => e.type === "exclusion"),
  };
}

export function frameAt(prepared, clock) {
  const index = Math.min(Math.floor(clock / TICK_SECONDS), prepared.attacks.length - 1);
  const attack = prepared.attacks[index];
  const local = clamp(clock - attack.second, 0, TICK_SECONDS);
  const players = positions(prepared, attack, local, clock);

  let start = { x: 50, y: 50 };
  if (index > 0) {
    const previous = prepared.attacks[index - 1];
    const end = TICK_SECONDS - 0.01;
    const previousPlayers = positions(prepared, previous, end, previous.second + end);
    start = ballInTick(previous, end, previousPlayers, start);
  }

  const excluded = {};
  ["home", "away"].forEach((side) => {
    excluded[side] = prepared.exclusions.some(
      (e) => e.side === side && e.second <= clock && clock < e.second + EXCLUSION_SECONDS
    );
  });

  return {
    players,
    ball: ballInTick(attack, local, players, start),
    excluded,
    goalSide: attack.outcome === "goal" && local >= SHOT_END ? attack.side : null,
  };
}

export function eventTime(event) {
  if (event.type === "goal") {
    return event.second + GOAL_DELAY;
  }
  if (event.type === "chance") {
    return event.second + CHANCE_DELAY;
  }
  return event.second;
}

export function scoreAt(match, clock) {
  const goals = match.events.filter((e) => e.type === "goal" && eventTime(e) <= clock);
  return {
    home: goals.filter((e) => e.side === "home").length,
    away: goals.filter((e) => e.side === "away").length,
  };
}

export function exclusionLeft(match, side, clock) {
  const event = match.events.find(
    (e) => e.type === "exclusion" && e.side === side && e.second <= clock && clock < e.second + EXCLUSION_SECONDS
  );
  return event ? Math.ceil(event.second + EXCLUSION_SECONDS - clock) : 0;
}