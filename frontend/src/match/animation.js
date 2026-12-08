export const MATCH_SECONDS = 240;
export const HALF_SECONDS = 120;
export const TICK_SECONDS = 5;
export const EXCLUSION_SECONDS = 15;

const BASE_X = { GK: 4, DF: 20, MF: 32, FW: 44 };
const ATTACK_PUSH = { DF: 24, MF: 32, FW: 36 };
const DEFEND_DROP = { DF: 9, MF: 13, FW: 16 };
const DRIBBLE = 7;

const ARRIVE = 0.6;
const SHOT_START = 3.0;
const SHOT_END = 3.7;
const PRESS_START = 1.8;
const BENCH_X = 44;
const BENCH_Y = 3;
const BLEND = 1.5;
const RESET_START = 3.9;
const CENTER = { x: 50, y: 50 };

export const CHANCE_DELAY = SHOT_START;
export const GOAL_DELAY = SHOT_END;

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

function lerpPoint(from, to, t) {
  const k = clamp(t, 0, 1);
  return { x: from.x + (to.x - from.x) * k, y: from.y + (to.y - from.y) * k };
}

function distance(a, b) {
  return Math.hypot(a.x - b.x, a.y - b.y);
}

function approach(from, to, weight, gap) {
  const d = distance(from, to);
  if (d <= gap) {
    return from;
  }
  return lerpPoint(from, to, (weight * (d - gap)) / d);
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
      position: entry.position,
    };
  });
  return bySlot;
}

function smooth(t) {
  const k = clamp(t, 0, 1);
  return k * k * (3 - 2 * k);
}

function teamShape(team, attacking, time) {
  return team.formation.map((base, slot) => {
    if (slot === 0) {
      return { x: base.x, y: base.y };
    }
    const shift = attacking ? ATTACK_PUSH[base.position] : -DEFEND_DROP[base.position];
    return { x: base.x + shift, y: base.y + 3 * Math.sin(time * 1.1 + slot * 1.7) };
  });
}

function kickoffShape(team) {
  return team.formation.map((base) => toGlobal(base, team.direction));
}

function toGlobal(point, direction) {
  const x = clamp(point.x, 2, 98);
  const y = clamp(point.y, 6, 94);
  return direction > 0 ? { x, y } : { x: 100 - x, y };
}

function holderAt(attack, local) {
  const count = attack.path.length;
  const span = (SHOT_START - ARRIVE) / count;
  if (local < ARRIVE) {
    return { index: 0, progress: 0, span, count };
  }
  const position = (local - ARRIVE) / span;
  const index = Math.min(Math.floor(position), count - 1);
  return { index, progress: clamp(position - index, 0, 1), span, count };
}

function shotTarget(attack, keeper) {
  const toRight = attack.side === "home";
  const spread = ((attack.second / TICK_SECONDS) % 5 - 2) * 5;
  if (attack.outcome === "goal") {
    return { x: toRight ? 99 : 1, y: 50 + spread };
  }
  if (attack.outcome === "saved") {
    return { x: keeper.x, y: keeper.y };
  }
  return { x: toRight ? 99.5 : 0.5, y: spread >= 0 ? 70 : 30 };
}

function stateAt(prepared, attack, local, time, start) {
  const attackingSide = attack.side;
  const defendingSide = attackingSide === "home" ? "away" : "home";
  const attackTeam = prepared.teams[attackingSide];
  const defendTeam = prepared.teams[defendingSide];

  const own = teamShape(attackTeam, true, time);
  const other = teamShape(defendTeam, false, time);

  const holder = holderAt(attack, local);
  const carrierSlot = attack.path[holder.index];
  const isShot = attack.outcome !== "lost";
  const isLast = holder.index === holder.count - 1;

  if (local >= ARRIVE) {
    const gains = {};
    attack.path.forEach((slot, index) => {
      if (index > holder.index || (index === holder.index && isLast && isShot)) {
        return;
      }
      const gain = index < holder.index ? 1 : holder.progress;
      gains[slot] = Math.max(gains[slot] ?? 0, gain);
    });
    Object.entries(gains).forEach(([slot, gain]) => {
      own[slot] = { x: own[slot].x + DRIBBLE * gain, y: own[slot].y };
    });

    if (isLast && isShot) {
      const carrier = own[carrierSlot];
      const receivedAt = ARRIVE + holder.index * holder.span;
      const run = clamp((local - receivedAt) / (SHOT_START - receivedAt), 0, 1);
      const shootX = 80 + ((attack.second / TICK_SECONDS) % 4) * 2.5;
      const spot = { x: shootX, y: 50 + (carrier.y - 50) * 0.4 };
      own[carrierSlot] = lerpPoint(carrier, spot, run);
    }
  }

  const blend = smooth(local / BLEND);
  const ideal = {
    [attackingSide]: own.map((p) => toGlobal(p, attackTeam.direction)),
    [defendingSide]: other.map((p) => toGlobal(p, defendTeam.direction)),
  };
  const players = {};
  ["home", "away"].forEach((side) => {
    players[side] = ideal[side].map((point, slot) => lerpPoint(start.players[side][slot], point, blend));
  });

  const holders = attack.path.map((slot) => players[attackingSide][slot]);
  const lastHolder = holders[holders.length - 1];

  if (!isShot) {
    const press = clamp((local - PRESS_START) / 1.0, 0, 1);
    const interceptor = players[defendingSide][attack.slot];
    players[defendingSide][attack.slot] = approach(interceptor, lastHolder, press, 3);
  }

  let ball;
  if (local < ARRIVE) {
    ball = lerpPoint(start.ball, holders[0], local / ARRIVE);
  } else if (local < SHOT_START) {
    if (holder.index >= holders.length - 1) {
      ball = lastHolder;
    } else {
      const travel = clamp((holder.progress - 0.4) / 0.6, 0, 1);
      ball = lerpPoint(holders[holder.index], holders[holder.index + 1], travel);
    }
  } else if (!isShot) {
    ball = lerpPoint(lastHolder, players[defendingSide][attack.slot], (local - SHOT_START) / 0.4);
  } else {
    const keeper = players[defendingSide][0];
    ball = lerpPoint(lastHolder, shotTarget(attack, keeper), (local - SHOT_START) / (SHOT_END - SHOT_START));
  }

  if (isShot) {
    const shooterY = attackTeam.formation[attack.slot].y;
    let presser = 1;
    for (let slot = 2; slot < defendTeam.formation.length; slot += 1) {
      const gap = Math.abs(defendTeam.formation[slot].y - shooterY);
      if (gap < Math.abs(defendTeam.formation[presser].y - shooterY)) {
        presser = slot;
      }
    }
    const press = clamp(local / SHOT_START, 0, 1) * 0.5;
    const defenders = players[defendingSide];
    defenders[presser] = approach(defenders[presser], ball, press, 5);
  }

  if (attack.outcome === "goal" && local > RESET_START) {
    const reset = smooth((local - RESET_START) / (TICK_SECONDS - RESET_START));
    ["home", "away"].forEach((side) => {
      const kickoff = prepared.kickoff[side];
      players[side] = players[side].map((point, slot) => lerpPoint(point, kickoff[slot], reset));
    });
    ball = lerpPoint(ball, CENTER, reset);
  }

  ["home", "away"].forEach((side) => {
    const keeper = players[side][0];
    players[side][0] = { x: keeper.x, y: clamp(50 + (ball.y - 50) * 0.5, 40, 60) };
  });

  let carrier = null;
  if (local >= ARRIVE && local < SHOT_START) {
    if (holder.index >= holders.length - 1 || holder.progress < 0.4) {
      carrier = { side: attackingSide, slot: carrierSlot };
    }
  } else if (!isShot && local >= SHOT_START + 0.4) {
    carrier = { side: defendingSide, slot: attack.slot };
  } else if (attack.outcome === "saved" && local >= SHOT_END) {
    carrier = { side: defendingSide, slot: 0 };
  }

  return { players, ball, carrier };
}

function exclusionWeight(exclusion, clock) {
  const end = exclusion.second + EXCLUSION_SECONDS;
  if (clock < exclusion.second || clock >= end) {
    return 0;
  }
  return Math.min(clamp(clock - exclusion.second, 0, 1), clamp(end - clock, 0, 1));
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
  const teams = {
    home: { formation: buildFormation(match.home_lineup), direction: 1 },
    away: { formation: buildFormation(match.away_lineup), direction: -1 },
  };
  const kickoff = { home: kickoffShape(teams.home), away: kickoffShape(teams.away) };

  const prepared = {
    teams,
    kickoff,
    attacks,
    exclusions: match.events
      .filter((e) => e.type === "exclusion")
      .map((e) => ({ ...e, slot: e.slot ?? 4 })),
    names: {
      home: match.home_lineup.map((entry) => entry.last_name),
      away: match.away_lineup.map((entry) => entry.last_name),
    },
    starts: [],
  };

  let start = { players: kickoff, ball: CENTER };
  attacks.forEach((attack) => {
    prepared.starts.push(start);
    const end = stateAt(prepared, attack, TICK_SECONDS, attack.second + TICK_SECONDS, start);
    start = { players: end.players, ball: end.ball };
  });

  return prepared;
}

export function frameAt(prepared, clock) {
  const index = Math.min(Math.floor(clock / TICK_SECONDS), prepared.attacks.length - 1);
  const attack = prepared.attacks[index];
  const local = clamp(clock - attack.second, 0, TICK_SECONDS);

  const { players, ball, carrier } = stateAt(prepared, attack, local, clock, prepared.starts[index]);

  const excluded = { home: null, away: null };
  prepared.exclusions.forEach((exclusion) => {
    const weight = exclusionWeight(exclusion, clock);
    if (weight === 0) {
      return;
    }
    const direction = prepared.teams[exclusion.side].direction;
    const bench = { x: direction > 0 ? BENCH_X : 100 - BENCH_X, y: BENCH_Y };
    const team = players[exclusion.side];
    team[exclusion.slot] = lerpPoint(team[exclusion.slot], bench, weight);
    excluded[exclusion.side] = exclusion.slot;
  });

  return {
    players,
    ball,
    carrier,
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