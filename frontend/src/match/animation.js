export const MATCH_SECONDS = 240;
export const HALF_SECONDS = 120;
export const EXCLUSION_SECONDS = 15;

export const STEP = 0.05;
export const PITCH_LENGTH = 40;
export const PITCH_WIDTH = 20;
export const SPRINT = 6.5;

const RUN = 5;
const DRIBBLE_SPEED = 5.5;
const JOG = 3;
const WALK = 1.5;
const KEEPER_SPEED = 4;
const ACCELERATION = 6;

const BASE_X = { GK: 4, DF: 20, MF: 32, FW: 44 };
const ATTACK_PUSH = { DF: 20, MF: 32, FW: 36 };
const ATTACK_LIMIT = { DF: 55, MF: 76, FW: 80 };
const DEFEND_RANGE = { DF: [8, 40], MF: [14, 52], FW: [44, 58] };

const ARRIVE = 0.7;
const SHOT_LEAD = 1.6;
const SHOT_FLIGHT = 0.6;
const GOAL_AFTER = 2.0;
const KEEP_END = 0.3;
const TACKLE_LEAD = 0.3;
const PRESS_START = 1.8;
const MARK_GAP = 2;
const CLOSE_GAP = 1.5;
const BEHIND_GAP = 1;
const PASS_TIME = 0.6;
const CUT_TIME = 1.2;
const BEATEN_SPEED = 2;
const KEEPER_HOLD = 0.25;
const OUT_BACK = 0.6;
const KICKOFF_WAIT = 0.8;
const KICKOFF_ARRIVE = 1.3;
const RESET_DELAY = 0.2;
const BALL_SPEED = 30;
const DOOR = { x: 50, y: 2 };
const LEAVE_TIME = 2.5;
const JUMP = 2;
const CENTER = { x: 50, y: 50 };
const FOUL_BALL = 2.0;
const FOUL_LATEST = 3.0;
const FOUL_REACH = 1.0;
const FOUL_PAUSE = 0.7;
const FREE_KICK_WAIT = 0.3;
const BRAKE = 2;
const BENCH_X = 44;
export const BENCH_Y = -9;

const BLOCK_FLIGHT = 0.2;
const LOOSE_TIME = 0.45;
const LOOSE_RANGE = 9;
const COLLECT_REACH = 1;
const PICK_REACH = 1.3;
const PICK_SETUP = 0.4;
const PICK_LATEST = 0.6;
const SET_PIECE_ARRIVE = { corner: 2.5, kick_in: 1.8 };
const KICK_OUT_LEAD = 0.9;
const POKE_TIME = 0.1;
const COVER_FROM = 48;
const COVER_WIDTH = 5;
const COVER_GAP = 3;
const CHASE_SPEED = 4.5;
const KEEPER_RUSH = 11;
const PENALTY_FOUL = 2.8;
const PENALTY_FOUL_LATEST = 3.6;
const PENALTY_ARRIVE = 2.5;
const PENALTY_SPOT = 86;
const PENALTY_LINE = 72;
const BALL_PLACING = 1.4;
const RUN_UP = 0.7;
const CORNER_SAFETY = ["DF", "MF", "FW"];

const SHOT_OUTCOMES = new Set(["goal", "saved", "missed", "blocked"]);
const CHANCE_OUTCOMES = new Set(["goal", "saved", "missed"]);
const LOOSE_BALLS = new Set(["mate", "rival", "out", "corner", "kick_in"]);

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

function lerpPoint(from, to, t) {
  const k = clamp(t, 0, 1);
  return { x: from.x + (to.x - from.x) * k, y: from.y + (to.y - from.y) * k };
}

export function metersBetween(a, b) {
  return Math.hypot(((a.x - b.x) * PITCH_LENGTH) / 100, ((a.y - b.y) * PITCH_WIDTH) / 100);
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

function inField(point) {
  return { x: clamp(point.x, 1.5, 98.5), y: clamp(point.y, 2, 98) };
}

function toGlobal(point, direction) {
  const x = clamp(point.x, 2, 98);
  const y = clamp(point.y, 6, 94);
  return direction > 0 ? { x, y } : { x: 100 - x, y };
}

function limitX(point, direction, min, max) {
  const local = direction > 0 ? point.x : 100 - point.x;
  const x = clamp(local, min, max);
  return { x: direction > 0 ? x : 100 - x, y: point.y };
}

function shotMode(attack) {
  if (!SHOT_OUTCOMES.has(attack.outcome)) {
    return null;
  }
  if (attack.style === "corner") {
    return "first";
  }
  if (attack.path.length < 2 || attack.style === "long" || attack.style === "breakaway") {
    return "space";
  }
  if (attack.style === "wing" || attack.style === "counter") {
    return "first";
  }
  return attack.index % 2 === 0 ? "first" : "space";
}

function phaseHolder(path, start, end, steps, local) {
  const count = path.length;
  const span = (end - start) / steps;
  if (local < start) {
    return { index: 0, progress: 0, span, count };
  }
  const position = (local - start) / span;
  const index = clamp(Math.floor(position), 0, count - 1);
  return { index, progress: clamp(position - index, 0, 1), span, count };
}

function isFoul(attack) {
  return attack.outcome === "foul" || attack.outcome === "penalty";
}

function foulEarliest(attack) {
  return attack.outcome === "penalty" ? PENALTY_FOUL : FOUL_BALL;
}

function foulLatest(attack) {
  return attack.outcome === "penalty" ? PENALTY_FOUL_LATEST : FOUL_LATEST;
}

function buildEnd(attack) {
  return isFoul(attack) ? foulEarliest(attack) : attack.shotStart;
}

function inBuild(attack, local) {
  if (isFoul(attack)) {
    return !isFoulStop(attack, local);
  }
  return local < attack.shotStart || (attack.outcome === "kept" && !LOOSE_BALLS.has(attack.ball_to));
}

function freeKickStart(attack) {
  return attack.contact + FOUL_PAUSE;
}

function holderAt(attack, local) {
  const count = attack.path.length;
  const cross = attack.style === "corner" && attack.outcome === "lost";
  const steps = cross || shotMode(attack) === "first" ? count - 1 : count;
  return phaseHolder(attack.path, attack.arrive, buildEnd(attack), steps, local);
}

function restartAt(attack, local) {
  return phaseHolder(attack.restart, freeKickStart(attack) + FREE_KICK_WAIT, attack.duration, attack.restart.length, local);
}

function isFoulStop(attack, local) {
  return isFoul(attack) && attack.contact !== undefined && local >= attack.contact;
}

function passStart(span) {
  return 1 - Math.min(0.6, PASS_TIME / span);
}

function localX(point, direction) {
  return direction > 0 ? point.x : 100 - point.x;
}

function isLoose(attack, local) {
  return LOOSE_BALLS.has(attack.ball_to) && local >= attack.shotEnd;
}

function looseSpot(attack, contact, players) {
  const goalX = attack.side === "home" ? 99.5 : 0.5;
  if (attack.ball_to === "corner") {
    return { x: attack.side === "home" ? 100.5 : -0.5, y: contact.y < 50 ? 10 : 90 };
  }
  if (attack.ball_to === "kick_in") {
    return { x: clamp(contact.x, 4, 96), y: contact.y < 50 ? -1 : 101 };
  }
  if (attack.ball_to === "out") {
    if (attack.outcome === "blocked" && attack.index % 2 === 0) {
      return { x: contact.x, y: contact.y < 50 ? 0.5 : 99.5 };
    }
    return { x: goalX, y: contact.y < 50 ? 25 : 75 };
  }
  const receiver = attack.receiver ? players[attack.receiver.side][attack.receiver.slot] : CENTER;
  const gap = metersBetween(contact, receiver);
  return lerpPoint(contact, receiver, gap > LOOSE_RANGE ? LOOSE_RANGE / gap : 1);
}

function setPieceSpot(attack, ball) {
  const y = ball.y < 50 ? 2 : 98;
  if (attack.setPiece === "corner") {
    return { x: attack.side === "home" ? 98.5 : 1.5, y };
  }
  return { x: clamp(ball.x, 3, 97), y };
}

function cornerTargets(attack, team, own, spot, excluded) {
  const near = spot.y < 50 ? 1 : -1;
  const field = team.formation
    .map((base, slot) => ({ slot, position: base.position }))
    .filter((entry) => entry.slot !== 0 && !attack.path.includes(entry.slot) && (!excluded || entry.slot !== excluded.slot))
    .sort((a, b) => CORNER_SAFETY.indexOf(a.position) - CORNER_SAFETY.indexOf(b.position) || a.slot - b.slot);
  const targets = {};
  field.forEach((entry, index) => {
    targets[entry.slot] = index === 0 ? { x: 50, y: 50 } : { x: 84 + index * 2, y: 50 + near * (index * 14 - 2) };
  });
  const receiver = attack.path[attack.path.length - 1];
  targets[receiver] =
    attack.outcome === "kept"
      ? { x: 86, y: 50 - near * 26 }
      : { x: 86 + (attack.index % 3), y: 50 + ((attack.index % 5) - 2) * 4 };
  return targets;
}

function nearestRival(attack, players, exclusion) {
  const shooter = players[attack.side][attack.slot];
  const rivals = players[attack.side === "home" ? "away" : "home"];
  return rivals
    .map((rival, slot) => ({ slot, gap: metersBetween(rival, shooter) }))
    .filter((entry) => entry.slot !== 0 && (!exclusion || entry.slot !== exclusion.slot))
    .sort((a, b) => a.gap - b.gap)[0].slot;
}

function penaltySide(attack) {
  return attack.index % 2 === 0 ? 1 : -1;
}

function penaltyTarget(attack, keeper) {
  const goalX = attack.side === "home" ? 99 : 1;
  const reach = { goal: 8, saved: 5, missed: 20 }[attack.outcome];
  return { x: attack.outcome === "saved" ? keeper.x : goalX, y: 50 + penaltySide(attack) * reach };
}

function shotTarget(attack, keeper) {
  if (attack.style === "penalty") {
    return penaltyTarget(attack, keeper);
  }
  const toRight = attack.side === "home";
  const spread = ((attack.index % 5) - 2) * 5;
  if (attack.outcome === "goal") {
    return { x: toRight ? 99 : 1, y: 50 + spread };
  }
  if (attack.outcome === "saved") {
    return { x: keeper.x, y: keeper.y };
  }
  return { x: toRight ? 99.5 : 0.5, y: spread >= 0 ? 70 : 30 };
}

function moveTowards(player, target, maxSpeed, acceleration = ACCELERATION) {
  const dxMeters = ((target.x - player.x) * PITCH_LENGTH) / 100;
  const dyMeters = ((target.y - player.y) * PITCH_WIDTH) / 100;
  const distance = Math.hypot(dxMeters, dyMeters);
  const speed = distance < 0.05 ? 0 : Math.min(maxSpeed, distance * 2);
  const wantX = distance ? (dxMeters / distance) * speed : 0;
  const wantY = distance ? (dyMeters / distance) * speed : 0;

  let changeX = wantX - player.vx;
  let changeY = wantY - player.vy;
  const change = Math.hypot(changeX, changeY);
  const limit = acceleration * STEP;
  if (change > limit) {
    changeX *= limit / change;
    changeY *= limit / change;
  }
  player.vx += changeX;
  player.vy += changeY;
  player.x = clamp(player.x + (player.vx * STEP * 100) / PITCH_LENGTH, 0, 100);
  player.y = Math.min(player.y + (player.vy * STEP * 100) / PITCH_WIDTH, 100);
}

function markingPairs(defending, attacking) {
  const field = (team) =>
    team.formation.map((base, slot) => ({ slot, x: base.x, y: base.y })).filter((entry) => entry.slot !== 0);
  const defenders = field(defending).sort((a, b) => a.x - b.x || a.y - b.y);
  const attackers = field(attacking).sort((a, b) => b.x - a.x || a.y - b.y);

  const pairs = {};
  const depths = [...new Set(defenders.map((entry) => entry.x))];
  let index = 0;
  depths.forEach((depth) => {
    const group = defenders.filter((entry) => entry.x === depth).sort((a, b) => a.y - b.y);
    const marked = group
      .map((_, offset) => attackers[Math.min(index + offset, attackers.length - 1)])
      .sort((a, b) => a.y - b.y);
    group.forEach((entry, offset) => {
      pairs[entry.slot] = marked[offset].slot;
    });
    index += group.length;
  });
  return pairs;
}

function activeExclusion(exclusions, side, clock) {
  return exclusions.find((e) => e.side === side && e.start <= clock && clock < e.second + EXCLUSION_SECONDS);
}

function forwardOf(point, direction, meters) {
  return { x: clamp(point.x + (direction * meters * 100) / PITCH_LENGTH, 2, 98), y: point.y };
}

function spaceAhead(carrier, direction, defenders) {
  return !defenders.some((defender, slot) => {
    if (slot === 0) {
      return false;
    }
    const ahead = (((defender.x - carrier.x) * direction) * PITCH_LENGTH) / 100;
    const side = (Math.abs(defender.y - carrier.y) * PITCH_WIDTH) / 100;
    return ahead > 0 && ahead < 7 && side < 4;
  });
}

function isCovered(carrier, direction, defenders, excluded) {
  const carrierX = localX(carrier, direction);
  return defenders.some((defender, slot) => {
    if (slot === 0 || (excluded && excluded.slot === slot)) {
      return false;
    }
    const side = (Math.abs(defender.y - carrier.y) * PITCH_WIDTH) / 100;
    return localX(defender, direction) > carrierX + 1 && side < COVER_WIDTH;
  });
}

function nearestDefender(carrier, defenders, excluded) {
  return defenders
    .map((defender, slot) => ({ slot, gap: metersBetween(defender, carrier) }))
    .filter((entry) => entry.slot !== 0 && (!excluded || entry.slot !== excluded.slot))
    .sort((a, b) => a.gap - b.gap)[0].slot;
}

function shotSpot(attack, team, shooter) {
  const variant = attack.index % 4;
  const baseY = team.formation[shooter].y;
  if (attack.style === "breakaway") {
    return { x: 85, y: 50 + (variant - 1.5) * 5 };
  }
  if (attack.style === "long") {
    return { x: 60 + variant * 2.5, y: 50 + (baseY - 50) * 0.6 };
  }
  if (attack.style === "wing") {
    return { x: 84 + variant, y: 50 + (variant - 1.5) * 4 };
  }
  if (attack.style === "counter") {
    return { x: 82 + variant * 2, y: 50 + (baseY - 50) * 0.3 };
  }
  return { x: 80 + variant * 2.5, y: 50 + (baseY - 50) * 0.4 };
}

function centerSpot(direction) {
  return { x: direction > 0 ? 48.5 : 51.5, y: 50 };
}

function targetsFor(prepared, attack, local, clock, players, ball, context) {
  const attackingSide = attack.side;
  const defendingSide = attackingSide === "home" ? "away" : "home";
  const attackTeam = prepared.teams[attackingSide];
  const defendTeam = prepared.teams[defendingSide];
  const direction = attackTeam.direction;
  const defendDirection = defendTeam.direction;
  const holder = holderAt(attack, local);
  const mode = shotMode(attack);
  const shooter = mode ? attack.slot : null;
  const breakaway = attack.style === "breakaway";
  const counter = attack.style === "counter" || breakaway;
  const own = players[attackingSide];
  const rivals = players[defendingSide];
  const pairs = prepared.marks[defendingSide];
  const excludedAttacker = activeExclusion(prepared.exclusions, attackingSide, clock);

  const targets = { home: [], away: [] };
  const speeds = { home: [], away: [] };
  let brake = false;

  attackTeam.formation.forEach((base, slot) => {
    if (slot === 0) {
      const keeper = toGlobal(base, direction);
      targets[attackingSide][slot] = { x: keeper.x, y: clamp(50 + (ball.y - 50) * 0.3, 42, 58) };
      speeds[attackingSide][slot] = KEEPER_SPEED;
      return;
    }
    const wobble = 4 * Math.sin(clock * 0.9 + slot * 1.7);
    targets[attackingSide][slot] = toGlobal(
      { x: Math.min(base.x + ATTACK_PUSH[base.position], ATTACK_LIMIT[base.position]), y: base.y + wobble },
      direction
    );
    speeds[attackingSide][slot] = counter ? SPRINT : RUN;
  });

  const carrierSlot = attack.path[holder.index];
  const nextSlot = attack.path[holder.index + 1];
  const tackled = attack.outcome === "lost" || isFoul(attack);
  const victimSlot = tackled ? attack.path[attack.path.length - 1] : null;

  const losing = tackled && carrierSlot === victimSlot;
  if (local >= attack.arrive && carrierSlot !== shooter && inBuild(attack, local)) {
    const carrier = own[carrierSlot];
    const limit = ATTACK_LIMIT[attackTeam.formation[carrierSlot].position];
    if (!losing && spaceAhead(carrier, direction, rivals)) {
      targets[attackingSide][carrierSlot] = limitX(forwardOf(carrier, direction, 6), direction, 0, limit);
      speeds[attackingSide][carrierSlot] = DRIBBLE_SPEED;
    } else {
      targets[attackingSide][carrierSlot] = carrier;
      speeds[attackingSide][carrierSlot] = JOG;
    }
  }

  if (nextSlot !== undefined && nextSlot !== shooter && nextSlot !== victimSlot && local < buildEnd(attack)) {
    const receiver = targets[attackingSide][nextSlot];
    const marker = Object.keys(pairs).find((slot) => pairs[slot] === nextSlot);
    const away = marker ? Math.sign(receiver.y - rivals[marker].y) || 1 : 1;
    targets[attackingSide][nextSlot] = { x: receiver.x, y: clamp(receiver.y + away * 10, 6, 94) };
  }

  let cuttingFrom = null;
  if (mode) {
    targets[attackingSide][shooter] = toGlobal(shotSpot(attack, attackTeam, shooter), direction);
    speeds[attackingSide][shooter] = attack.style === "long" ? RUN : SPRINT;

    const hasBall = carrierSlot === shooter && local >= attack.arrive;
    if (mode === "space" && attack.outcome !== "blocked" && !breakaway && hasBall && local >= attack.shotStart - CUT_TIME && local < attack.shotStart) {
      const me = own[shooter];
      const marker = Object.keys(pairs).find((slot) => pairs[slot] === shooter);
      const pressure = rivals.reduce((sum, rival, slot) => {
        if (slot === 0) {
          return sum;
        }
        const gap = Math.max(metersBetween(rival, me), 0.5);
        return sum + Math.sign(me.y - rival.y || 1) / gap;
      }, 0);
      const away = Math.sign(pressure) || 1;
      targets[attackingSide][shooter] = { x: forwardOf(me, direction, 1).x, y: clamp(me.y + away * 22, 8, 92) };
      speeds[attackingSide][shooter] = DRIBBLE_SPEED;
      cuttingFrom = marker;
    }

    if (attack.style === "wing" && attack.path.length >= 2) {
      const crosser = attack.path[attack.path.length - 2];
      if (crosser !== shooter && attackTeam.formation[crosser].position !== "DF") {
        const wide = attackTeam.formation[crosser].y < 50 ? 8 : 92;
        targets[attackingSide][crosser] = toGlobal({ x: 78, y: wide }, direction);
        speeds[attackingSide][crosser] = SPRINT;
      }
    }
  }

  if (attack.setPiece && context.setPieceSpot) {
    if (attack.style === "corner") {
      const spots = cornerTargets(attack, attackTeam, own, context.setPieceSpot, excludedAttacker);
      Object.entries(spots).forEach(([slot, spot]) => {
        targets[attackingSide][slot] = toGlobal(spot, direction);
        speeds[attackingSide][slot] = SPRINT;
      });
    }
    if (holder.index === 0 && local < attack.shotStart) {
      const taker = attack.path[0];
      targets[attackingSide][taker] = attack.picked === undefined ? inField(ball) : context.setPieceSpot;
      speeds[attackingSide][taker] = attack.picked === undefined ? SPRINT : RUN;
    }
  }

  defendTeam.formation.forEach((base, slot) => {
    if (slot === 0) {
      const keeper = toGlobal(base, defendDirection);
      targets[defendingSide][slot] = { x: keeper.x, y: clamp(50 + (ball.y - 50) * 0.5, 40, 60) };
      speeds[defendingSide][slot] = KEEPER_SPEED;
      return;
    }
    const markedSlot = pairs[slot];
    let reference;
    let gap = MARK_GAP;
    if (excludedAttacker && excludedAttacker.slot === markedSlot) {
      reference = ball;
      gap = 4;
    } else {
      const now = own[markedSlot];
      const next = targets[attackingSide][markedSlot];
      reference = localX(now, defendDirection) <= localX(next, defendDirection) ? now : next;
    }
    const referenceX = localX(reference, defendDirection);
    const [min, max] = DEFEND_RANGE[base.position];
    const behindX = referenceX - (BEHIND_GAP * 100) / PITCH_LENGTH;
    let x = Math.min(clamp(referenceX - (gap * 100) / PITCH_LENGTH, min, max), behindX);
    if (base.position === "FW") {
      x = Math.max(x, min);
    }
    x = clamp(x, 2, 98);
    const y = reference.y + (50 - reference.y) * 0.15;
    targets[defendingSide][slot] = { x: defendDirection > 0 ? x : 100 - x, y: clamp(y, 6, 94) };

    const behind = localX(rivals[slot], defendDirection) > behindX;
    speeds[defendingSide][slot] = behind || counter ? SPRINT : RUN;
  });

  if (breakaway && local >= attack.arrive * 0.5) {
    const runner = own[shooter ?? victimSlot];
    defendTeam.formation.forEach((_, slot) => {
      if (slot === 0) {
        const angle = clamp(50 + (runner.y - 50) * 0.5, 38, 62);
        const rushing = carrierSlot === (shooter ?? victimSlot);
        targets[defendingSide][0] = toGlobal({ x: rushing ? KEEPER_RUSH : 6, y: angle }, defendDirection);
        return;
      }
      const defender = rivals[slot];
      const ahead = localX(defender, direction) > localX(runner, direction) - 4;
      const aside = Math.sign(defender.y - runner.y) || 1;
      targets[defendingSide][slot] = ahead
        ? { x: forwardOf(defender, -direction, 5).x, y: clamp(defender.y + aside * 8, 6, 94) }
        : forwardOf(runner, -direction, MARK_GAP);
      speeds[defendingSide][slot] = ahead ? SPRINT : CHASE_SPEED;
    });
  } else if (!breakaway && attack.style !== "corner" && attack.style !== "penalty" && attack.outcome !== "penalty" && local < attack.shotStart && !isFoulStop(attack, local)) {
    const excluded = activeExclusion(prepared.exclusions, defendingSide, clock);
    const watched = new Set([carrierSlot, shooter ?? nextSlot ?? carrierSlot]);
    watched.forEach((slot) => {
      const runner = own[slot];
      if (localX(runner, direction) < COVER_FROM || isCovered(runner, direction, rivals, excluded)) {
        return;
      }
      const hold = shooter === null ? forwardOf(runner, -direction, COVER_GAP) : runner;
      targets[attackingSide][slot] = { x: hold.x, y: targets[attackingSide][slot].y };
      speeds[attackingSide][slot] = shooter === null ? RUN : JOG;
      const closer = nearestDefender(runner, rivals, excluded);
      targets[defendingSide][closer] = forwardOf(runner, direction, COVER_GAP);
      speeds[defendingSide][closer] = SPRINT;
      if (closer === cuttingFrom) {
        cuttingFrom = null;
      }
    });
  }

  if (cuttingFrom !== null) {
    speeds[defendingSide][cuttingFrom] = BEATEN_SPEED;
  }

  if (attack.outcome === "lost") {
    const victim = own[victimSlot];
    if (local < attack.shotStart && attack.style !== "corner") {
      speeds[attackingSide][victimSlot] = Math.min(speeds[attackingSide][victimSlot], JOG);
    }
    const near = metersBetween(rivals[attack.slot], victim) < MARK_GAP + 2;
    if (near && local < Math.min(PRESS_START, attack.shotStart - 0.6)) {
      targets[defendingSide][attack.slot] = forwardOf(victim, direction, MARK_GAP);
    } else if (local < attack.shotStart) {
      targets[defendingSide][attack.slot] = victim;
    } else {
      targets[defendingSide][attack.slot] = forwardOf(rivals[attack.slot], -direction, 4);
    }
    speeds[defendingSide][attack.slot] = SPRINT;
  } else if (isFoul(attack) && !isFoulStop(attack, local)) {
    const victim = own[victimSlot];
    if (attack.outcome === "penalty") {
      targets[attackingSide][victimSlot] = toGlobal(shotSpot(attack, attackTeam, victimSlot), direction);
      speeds[attackingSide][victimSlot] = metersBetween(rivals[attack.slot], victim) > MARK_GAP + 1 ? RUN : SPRINT;
    } else {
      speeds[attackingSide][victimSlot] = Math.min(speeds[attackingSide][victimSlot], JOG);
    }
    targets[defendingSide][attack.slot] = victim;
    speeds[defendingSide][attack.slot] = SPRINT;
  } else if ((attack.outcome === "kept" || (attack.outcome === "blocked" && local < attack.shotEnd)) && local >= attack.arrive) {
    const excluded = activeExclusion(prepared.exclusions, defendingSide, clock);
    const free = (slot) => Number(slot) !== 0 && (!excluded || Number(slot) !== excluded.slot);
    const keptSlot = attack.path[attack.path.length - 1];
    const carrier = own[keptSlot];
    let closer = Object.keys(pairs).find((slot) => pairs[slot] === keptSlot && free(slot));
    if (closer === undefined) {
      closer = rivals
        .map((rival, slot) => ({ slot, gap: metersBetween(rival, carrier) }))
        .filter((entry) => free(entry.slot))
        .sort((a, b) => a.gap - b.gap)[0].slot;
    }
    targets[defendingSide][closer] = forwardOf(carrier, direction, CLOSE_GAP);
    speeds[defendingSide][closer] = SPRINT;
  }

  if (isFoulStop(attack, local)) {
    if (attack.outcome === "penalty" || local < freeKickStart(attack)) {
      brake = true;
      ["home", "away"].forEach((side) => {
        players[side].forEach((player, slot) => {
          targets[side][slot] = { x: player.x, y: player.y };
          speeds[side][slot] = SPRINT;
        });
      });
      const victim = own[victimSlot];
      const fouler = rivals[attack.slot];
      const close = metersBetween(fouler, victim) < FOUL_REACH;
      targets[defendingSide][attack.slot] = close ? { x: fouler.x, y: fouler.y } : victim;
      speeds[defendingSide][attack.slot] = close ? JOG : SPRINT;
    } else {
      attackTeam.formation.forEach((_, slot) => {
        speeds[attackingSide][slot] = JOG;
      });
      const restart = restartAt(attack, local);
      const holderSlot = attack.restart[restart.index];
      const receiverSlot = attack.restart[restart.index + 1];
      if (restart.index === 0) {
        targets[attackingSide][holderSlot] = context.foulSpot;
      } else {
        targets[attackingSide][holderSlot] = own[holderSlot];
      }
      if (receiverSlot !== undefined) {
        const receiver = targets[attackingSide][receiverSlot];
        const marker = Object.keys(pairs).find((slot) => pairs[slot] === receiverSlot);
        const away = marker ? Math.sign(receiver.y - rivals[marker].y) || 1 : 1;
        targets[attackingSide][receiverSlot] = { x: receiver.x, y: clamp(receiver.y + away * 10, 6, 94) };
        speeds[attackingSide][receiverSlot] = RUN;
      }
    }
  }

  if (isLoose(attack, local) && attack.receiver && context.looseSpot) {
    const { side, slot } = attack.receiver;
    const spot = inField(context.looseSpot);
    targets[side][slot] = attack.collected === undefined ? spot : players[side][slot];
    speeds[side][slot] = SPRINT;
  } else if (attack.ball_to === "rival" && attack.style !== "penalty" && attack.receiver && local >= attack.arrive) {
    const { slot } = attack.receiver;
    if (slot !== shooter && slot !== carrierSlot && slot !== nextSlot) {
      const limit = ATTACK_LIMIT[attackTeam.formation[slot].position];
      targets[attackingSide][slot] = toGlobal({ x: limit, y: attackTeam.formation[slot].y < 50 ? 38 : 62 }, direction);
      speeds[attackingSide][slot] = SPRINT;
    }
  }

  if (attack.style === "penalty" && local < attack.shotEnd) {
    ["home", "away"].forEach((side) => {
      const lane = side === attackingSide ? 0 : 9;
      let place = 0;
      prepared.teams[side].formation.forEach((_, slot) => {
        if (slot === 0 || (side === attackingSide && slot === shooter)) {
          return;
        }
        targets[side][slot] = toGlobal({ x: PENALTY_LINE - (place % 2) * 3, y: 18 + lane + place * 18 }, direction);
        speeds[side][slot] = RUN;
        place += 1;
      });
    });
    const running = local >= attack.shotStart - RUN_UP;
    targets[attackingSide][shooter] = toGlobal({ x: running ? PENALTY_SPOT : PENALTY_SPOT - 6, y: 50 }, direction);
    speeds[attackingSide][shooter] = SPRINT;
    const dive = local >= attack.shotStart ? penaltySide(attack) * (attack.outcome === "saved" ? 5 : -5) : 0;
    targets[defendingSide][0] = toGlobal({ x: 2.5, y: 50 + dive }, defendDirection);
    speeds[defendingSide][0] = SPRINT;
  }

  const waiting = attack.kickoff && local < KICKOFF_WAIT;
  if ((attack.outcome === "goal" && local > attack.shotEnd) || waiting) {
    ["home", "away"].forEach((side) => {
      prepared.kickoff[side].forEach((point, slot) => {
        const tackler = waiting && attack.outcome === "lost" && side === defendingSide && slot === attack.slot;
        targets[side][slot] = tackler ? limitX(targets[side][slot], defendDirection, 0, 49) : point;
        speeds[side][slot] = SPRINT;
      });
    });
  }

  const kicker = context.kicker;
  const kickoffNow = attack.kickoff && local < attack.arrive;
  const kickoffNext = attack.outcome === "goal" && local > attack.shotEnd;
  if (kicker && (kickoffNow || kickoffNext)) {
    targets[kicker.side][kicker.slot] = centerSpot(prepared.teams[kicker.side].direction);
    speeds[kicker.side][kicker.slot] = SPRINT;
  }

  ["home", "away"].forEach((side) => {
    const exclusion = activeExclusion(prepared.exclusions, side, clock);
    if (exclusion) {
      targets[side][exclusion.slot] = benchSpot(prepared.teams[side].direction);
      speeds[side][exclusion.slot] = clock < exclusion.second ? WALK : JOG;
    }
  });

  return { targets, speeds, brake };
}

function passBall(holders, holder) {
  if (holder.index >= holders.length - 1) {
    return holders[holders.length - 1];
  }
  const start = passStart(holder.span);
  const travel = clamp((holder.progress - start) / (1 - start), 0, 1);
  return lerpPoint(holders[holder.index], holders[holder.index + 1], travel);
}

function ballFor(attack, local, players, memory) {
  const defendingSide = attack.side === "home" ? "away" : "home";
  const own = players[attack.side];
  const holders = attack.path.map((slot) => own[slot]);
  const holder = holderAt(attack, local);
  const lastHolder = holders[holders.length - 1];

  if (attack.style === "penalty" && local < attack.shotStart) {
    const spot = toGlobal({ x: PENALTY_SPOT, y: 50 }, attack.side === "home" ? 1 : -1);
    return lerpPoint(memory.tickStartBall, spot, local / BALL_PLACING);
  }
  if (local < attack.arrive) {
    if (attack.setPiece) {
      return attack.picked === undefined ? memory.tickStartBall : holders[0];
    }
    if (attack.kickoff) {
      return lerpPoint(CENTER, holders[0], (local - KICKOFF_WAIT) / (attack.arrive - KICKOFF_WAIT));
    }
    if (attack.fromKeeper) {
      return lerpPoint(own[0], holders[0], (local - KEEPER_HOLD) / (attack.arrive - KEEPER_HOLD));
    }
    return lerpPoint(memory.tickStartBall, holders[0], local / attack.arrive);
  }
  if (inBuild(attack, local)) {
    return passBall(holders, holder);
  }
  if (isFoul(attack)) {
    if (attack.outcome === "penalty" || local < freeKickStart(attack) + FREE_KICK_WAIT) {
      return memory.foulSpot;
    }
    return passBall(attack.restart.map((slot) => own[slot]), restartAt(attack, local));
  }
  if (!memory.shotFrom) {
    memory.shotFrom = attack.style === "penalty" ? { ...memory.ball } : { ...lastHolder };
  }
  if (attack.outcome === "lost") {
    return lerpPoint(memory.shotFrom, players[defendingSide][attack.slot], (local - attack.shotStart) / 0.3);
  }
  if (!memory.shotTarget) {
    memory.shotTarget =
      attack.outcome === "kept"
        ? memory.shotFrom
        : attack.outcome === "blocked"
        ? { ...players[defendingSide][memory.blocker] }
        : shotTarget(attack, players[defendingSide][0]);
  }
  const keeper = players[defendingSide][0];
  if (memory.looseSpot) {
    if (attack.collected !== undefined) {
      return { ...players[attack.receiver.side][attack.receiver.slot] };
    }
    return lerpPoint(memory.shotTarget, memory.looseSpot, (local - attack.shotEnd) / LOOSE_TIME);
  }
  if (attack.outcome === "saved" && local >= attack.shotEnd) {
    return { ...keeper };
  }
  const outReturn = attack.duration - OUT_BACK;
  if (attack.outcome === "missed" && local >= outReturn) {
    return lerpPoint(memory.shotTarget, keeper, (local - outReturn) / OUT_BACK);
  }
  const flight = lerpPoint(memory.shotFrom, memory.shotTarget, (local - attack.shotStart) / (attack.shotEnd - attack.shotStart));
  const resetStart = attack.shotEnd + RESET_DELAY;
  if (attack.outcome === "goal" && local > resetStart) {
    return lerpPoint(memory.shotTarget, CENTER, (local - resetStart) / (attack.duration - resetStart));
  }
  return flight;
}

function snapshot(players) {
  return {
    home: players.home.map((p) => ({ x: p.x, y: p.y })),
    away: players.away.map((p) => ({ x: p.x, y: p.y })),
  };
}

function frontKicker(prepared, side, clock) {
  const formation = prepared.teams[side].formation;
  const exclusion = activeExclusion(prepared.exclusions, side, clock);
  let best = null;
  formation.forEach((base, slot) => {
    if (slot === 0 || (exclusion && exclusion.slot === slot)) {
      return;
    }
    if (best === null || base.x > formation[best].x) {
      best = slot;
    }
  });
  return { side, slot: best };
}

function nearestKicker(prepared, players, side, clock) {
  const exclusion = activeExclusion(prepared.exclusions, side, clock);
  const spot = centerSpot(prepared.teams[side].direction);
  let best = null;
  players[side].forEach((player, slot) => {
    if (slot === 0 || (exclusion && exclusion.slot === slot)) {
      return;
    }
    const gap = metersBetween(player, spot);
    if (!best || gap < best.gap) {
      best = { slot, gap };
    }
  });
  return { side, slot: best.slot };
}

function benchSpot(direction) {
  return { x: direction > 0 ? BENCH_X : 100 - BENCH_X, y: BENCH_Y };
}

function lineUp(prepared, players, kicker, clock) {
  ["home", "away"].forEach((side) => {
    const exclusion = activeExclusion(prepared.exclusions, side, clock);
    prepared.kickoff[side].forEach((point, slot) => {
      const spot = exclusion && exclusion.slot === slot ? benchSpot(prepared.teams[side].direction) : point;
      Object.assign(players[side][slot], { x: spot.x, y: spot.y, vx: 0, vy: 0 });
    });
  });
  Object.assign(players[kicker.side][kicker.slot], centerSpot(prepared.teams[kicker.side].direction));
}

function simulate(prepared) {
  prepared.kickers = [];
  const players = {
    home: prepared.kickoff.home.map((p) => ({ ...p, vx: 0, vy: 0 })),
    away: prepared.kickoff.away.map((p) => ({ ...p, vx: 0, vy: 0 })),
  };
  let ball = { ...CENTER };
  const frames = [];
  let memory = null;
  let currentTick = -1;
  let kicker = null;

  const steps = Math.round(MATCH_SECONDS / STEP);
  for (let step = 0; step <= steps; step += 1) {
    const clock = step * STEP;
    const tick = attackIndexAt(prepared, clock);
    const attack = prepared.attacks[tick];
    const local = clamp(clock - attack.second, 0, attack.duration);

    prepared.substitutions
      .filter((entry) => !entry.from && clock + STEP / 2 >= entry.second)
      .forEach((entry) => {
        const player = players[entry.side][entry.slot];
        entry.from = { x: player.x, y: player.y };
        if (entry.slot !== 0 && !attack.halfStart) {
          Object.assign(player, DOOR, { vx: 0, vy: 0 });
        }
      });

    if (tick !== currentTick) {
      currentTick = tick;
      if (attack.halfStart) {
        kicker = frontKicker(prepared, attack.side, clock);
        lineUp(prepared, players, kicker, clock);
        ball = { ...CENTER };
      } else if (!attack.kickoff) {
        kicker = null;
      }
      memory = { tickStartBall: { ...ball }, shotFrom: null, shotTarget: null };
      prepared.kickers[tick] = attack.kickoff ? kicker : null;
    }

    if (attack.outcome === "goal" && local > attack.shotEnd && !memory.kickerChosen) {
      const conceding = attack.side === "home" ? "away" : "home";
      kicker = nearestKicker(prepared, players, conceding, clock);
      memory.kickerChosen = true;
    }

    if (isFoul(attack) && attack.contact === undefined && local >= foulEarliest(attack)) {
      const defending = attack.side === "home" ? "away" : "home";
      const victim = players[attack.side][attack.path[attack.path.length - 1]];
      if (metersBetween(players[defending][attack.slot], victim) < FOUL_REACH || local >= foulLatest(attack)) {
        attack.contact = local;
        memory.foulSpot = { ...victim };
        if (attack.exclusion) {
          attack.exclusion.start = attack.second + freeKickStart(attack);
        }
      }
    }

    if (attack.setPiece) {
      memory.setPieceSpot = memory.setPieceSpot ?? setPieceSpot(attack, ball);
      if (attack.picked === undefined && metersBetween(players[attack.side][attack.path[0]], ball) < PICK_REACH) {
        attack.picked = local;
      }
      const ready = attack.picked !== undefined && local >= attack.picked + PICK_SETUP;
      if (!ready && local + STEP >= attack.arrive && attack.arrive < attack.shotStart - PICK_LATEST) {
        attack.arrive = local + 2 * STEP;
      }
    }

    if (attack.outcome === "blocked" && memory.blocker === undefined && local >= attack.shotStart) {
      const defending = attack.side === "home" ? "away" : "home";
      memory.blocker = nearestRival(attack, players, activeExclusion(prepared.exclusions, defending, clock));
    }

    if (isLoose(attack, local) && memory.shotTarget) {
      memory.looseSpot = memory.looseSpot ?? looseSpot(attack, memory.shotTarget, players);
      if (attack.collected === undefined && attack.receiver && ["mate", "rival"].includes(attack.ball_to)) {
        const receiver = players[attack.receiver.side][attack.receiver.slot];
        const settled = local >= attack.shotEnd + LOOSE_TIME;
        if (settled && metersBetween(receiver, memory.looseSpot) < COLLECT_REACH) {
          attack.collected = local;
        }
      }
    }

    if (step > 0) {
      const { targets, speeds, brake } = targetsFor(prepared, attack, local, clock, players, ball, {
        kicker,
        foulSpot: memory.foulSpot,
        looseSpot: memory.looseSpot,
        setPieceSpot: memory.setPieceSpot,
      });
      ["home", "away"].forEach((side) => {
        players[side].forEach((player, slot) =>
          moveTowards(player, targets[side][slot], speeds[side][slot], brake ? ACCELERATION * BRAKE : ACCELERATION)
        );
      });
    }

    memory.ball = ball;
    const wanted = ballFor(attack, local, players, memory);
    const gap = metersBetween(ball, wanted);
    const reach = BALL_SPEED * STEP;
    ball = gap <= reach || step === 0 || (local === 0 && attack.halfStart) ? wanted : lerpPoint(ball, wanted, reach / gap);
    frames.push({ players: snapshot(players), ball: { ...ball } });
  }
  return frames;
}

function halfEnd(second) {
  return second < HALF_SECONDS ? HALF_SECONDS : MATCH_SECONDS;
}

function timedAttacks(events) {
  const attacks = events
    .filter((e) => e.type === "attack")
    .map((e) => ({ ...e, style: e.style ?? "build" }))
    .sort((a, b) => a.second - b.second);
  attacks.forEach((attack, index) => {
    const previous = attacks[index - 1];
    const next = attacks[index + 1];
    const end = halfEnd(attack.second);
    attack.index = index;
    attack.halfStart = attack.second === 0 || attack.second === HALF_SECONDS;
    const changed = previous && previous.side !== attack.side;
    attack.kickoff = attack.halfStart || (changed && previous.outcome === "goal");
    const keeperBall = previous && (previous.outcome === "missed" || previous.ball_to === "keeper" || (previous.outcome === "saved" && !LOOSE_BALLS.has(previous.ball_to)));
    attack.fromKeeper = !attack.halfStart && changed && keeperBall;
    attack.receiver =
      LOOSE_BALLS.has(attack.ball_to) && next && next.second < end ? { side: next.side, slot: next.path[0] } : null;
    attack.setPiece = !attack.halfStart && previous && SET_PIECE_ARRIVE[previous.ball_to] ? previous.ball_to : null;
    if (attack.style === "penalty") {
      attack.setPiece = null;
    }
    attack.arrive = attack.style === "penalty" ? PENALTY_ARRIVE : attack.kickoff ? KICKOFF_ARRIVE : (SET_PIECE_ARRIVE[attack.setPiece] ?? ARRIVE);
    attack.duration = next && next.second < end ? next.second - attack.second : end - attack.second;
    let shotStart = attack.duration - SHOT_LEAD;
    if (attack.outcome === "goal") {
      shotStart = attack.duration - GOAL_AFTER - SHOT_FLIGHT;
    } else if (attack.outcome === "kept") {
      shotStart = attack.duration - (LOOSE_BALLS.has(attack.ball_to) ? KICK_OUT_LEAD : KEEP_END);
    } else if (attack.outcome === "lost") {
      shotStart = attack.duration - TACKLE_LEAD;
    }
    attack.shotStart = Math.max(attack.arrive + 0.4, shotStart);
    const flights = { blocked: BLOCK_FLIGHT, kept: POKE_TIME };
    attack.shotEnd = attack.shotStart + (flights[attack.outcome] ?? SHOT_FLIGHT);
  });
  return attacks;
}

function attackIndexAt(prepared, clock) {
  const attacks = prepared.attacks;
  let low = 0;
  let high = attacks.length - 1;
  while (low < high) {
    const middle = Math.ceil((low + high) / 2);
    if (attacks[middle].second <= clock) {
      low = middle;
    } else {
      high = middle - 1;
    }
  }
  return low;
}

export function prepareMatch(match) {
  if (!match.home_lineup?.length || !match.away_lineup?.length) {
    return null;
  }
  const freeKicks = match.events.filter((e) => e.type === "free_kick");
  const attacks = timedAttacks(match.events);
  attacks
    .filter((attack) => attack.outcome === "foul")
    .forEach((attack) => {
      const freeKick = freeKicks.find((e) => e.second === attack.second && e.side === attack.side);
      attack.restart = freeKick?.path?.length ? freeKick.path : [attack.path[attack.path.length - 1]];
    });
  if (attacks.length === 0) {
    return null;
  }
  const teams = {
    home: { formation: buildFormation(match.home_lineup), direction: 1 },
    away: { formation: buildFormation(match.away_lineup), direction: -1 },
  };

  const prepared = {
    teams,
    kickoff: {
      home: teams.home.formation.map((base) => toGlobal(base, 1)),
      away: teams.away.formation.map((base) => toGlobal(base, -1)),
    },
    marks: {
      home: markingPairs(teams.home, teams.away),
      away: markingPairs(teams.away, teams.home),
    },
    attacks,
    exclusions: match.events
      .filter((e) => e.type === "exclusion")
      .map((e) => {
        const exclusion = { ...e, slot: e.slot ?? 4, start: e.second };
        const foul = attacks.find(
          (a) =>
            isFoul(a) &&
            Math.abs(a.second + a.duration - e.second) < 0.05 &&
            a.side !== e.side &&
            a.slot === e.slot
        );
        if (foul) {
          foul.exclusion = exclusion;
        }
        return exclusion;
      }),
    substitutions: (match.substitutions ?? [])
      .filter((entry) => entry.second !== null)
      .map(({ side, slot, second }) => ({ side, slot, second, from: null })),
  };
  prepared.frames = simulate(prepared);
  return prepared;
}

function carrierAt(attack, local, kicker) {
  const holder = holderAt(attack, local);
  const defendingSide = attack.side === "home" ? "away" : "home";
  if (local < KEEPER_HOLD && attack.fromKeeper) {
    return { side: attack.side, slot: 0 };
  }
  if (attack.kickoff && local < KICKOFF_WAIT && kicker) {
    return kicker;
  }
  if (attack.style === "penalty" && local < attack.shotEnd) {
    return local >= attack.arrive && local < attack.shotStart ? { side: attack.side, slot: attack.slot } : null;
  }
  if (attack.setPiece && local < attack.arrive) {
    return attack.picked !== undefined && local >= attack.picked ? { side: attack.side, slot: attack.path[0] } : null;
  }
  if (isFoulStop(attack, local)) {
    if (attack.outcome === "penalty" || local < freeKickStart(attack) + FREE_KICK_WAIT) {
      return { side: attack.side, slot: attack.path[attack.path.length - 1] };
    }
    const restart = restartAt(attack, local);
    if (restart.index >= restart.count - 1 || restart.progress < passStart(restart.span)) {
      return { side: attack.side, slot: attack.restart[restart.index] };
    }
    return null;
  }
  if (local >= attack.arrive && inBuild(attack, local)) {
    if (holder.index >= holder.count - 1 || holder.progress < passStart(holder.span)) {
      return { side: attack.side, slot: attack.path[holder.index] };
    }
    return null;
  }
  if (attack.outcome === "lost" && local >= attack.shotStart + 0.3) {
    return { side: defendingSide, slot: attack.slot };
  }
  if (isLoose(attack, local)) {
    return attack.collected !== undefined && local >= attack.collected ? attack.receiver : null;
  }
  if (attack.outcome === "saved" && local >= attack.shotEnd) {
    return { side: defendingSide, slot: 0 };
  }
  return null;
}

export function frameAt(prepared, clock) {
  const time = clamp(clock, 0, MATCH_SECONDS);
  const position = time / STEP;
  const index = Math.min(Math.floor(position), prepared.frames.length - 1);
  const next = Math.min(index + 1, prepared.frames.length - 1);
  const fraction = position - index;
  const a = prepared.frames[index];
  const b = prepared.frames[next];

  const players = {};
  ["home", "away"].forEach((side) => {
    players[side] = a.players[side].map((point, slot) => {
      const target = b.players[side][slot];
      return metersBetween(point, target) > JUMP ? point : lerpPoint(point, target, fraction);
    });
  });

  const tick = attackIndexAt(prepared, time);
  const attack = prepared.attacks[tick];
  const local = clamp(time - attack.second, 0, attack.duration);

  const excluded = { home: null, away: null };
  ["home", "away"].forEach((side) => {
    const exclusion = activeExclusion(prepared.exclusions, side, time);
    if (exclusion) {
      excluded[side] = exclusion.slot;
    }
  });

  return {
    players,
    ball: lerpPoint(a.ball, b.ball, fraction),
    carrier: carrierAt(attack, local, prepared.kickers[tick]),
    excluded,
    leaving: prepared.substitutions
      .filter((entry) => entry.from && entry.second <= time && time < entry.second + LEAVE_TIME)
      .map((entry) => ({
        side: entry.side,
        slot: entry.slot,
        ...lerpPoint(entry.from, { x: DOOR.x, y: BENCH_Y }, (time - entry.second) / LEAVE_TIME),
      })),
    goalSide: attack.outcome === "goal" && local >= attack.shotEnd ? attack.side : null,
  };
}

function assistSlot(attack) {
  const passer = attack.path[attack.path.length - 2];
  return attack.style === "penalty" || passer === undefined || passer === attack.slot ? null : passer;
}

export function statsAt(match, clock) {
  const empty = () => ({ time: 0, possession: 50, shots: 0, onTarget: 0, corners: 0, fouls: 0 });
  const stats = { home: empty(), away: empty() };
  timedAttacks(match.events).forEach((attack) => {
    if (attack.second > clock) {
      return;
    }
    const own = stats[attack.side];
    const rival = stats[attack.side === "home" ? "away" : "home"];
    own.time += Math.min(attack.duration, clock - attack.second);
    if (attack.style === "corner") {
      own.corners += 1;
    }
    if (isFoul(attack) && clock >= attack.second + foulLatest(attack)) {
      rival.fouls += 1;
    }
    if (SHOT_OUTCOMES.has(attack.outcome) && clock >= attack.second + attack.shotEnd) {
      own.shots += 1;
      if (attack.outcome === "goal" || attack.outcome === "saved") {
        own.onTarget += 1;
      }
    }
  });
  const total = stats.home.time + stats.away.time;
  if (total > 0) {
    stats.home.possession = Math.round((stats.home.time / total) * 100);
    stats.away.possession = 100 - stats.home.possession;
  }
  return stats;
}

export function matchFeed(match) {
  const feed = [];
  timedAttacks(match.events).forEach((attack) => {
    if (attack.style === "corner") {
      feed.push({ type: "corner", side: attack.side, time: attack.second });
    }
    if (attack.style === "penalty") {
      feed.push({ type: "penalty", side: attack.side, slot: attack.slot, time: attack.second });
      if (attack.outcome !== "goal") {
        feed.push({ type: `penalty_${attack.outcome}`, side: attack.side, slot: attack.slot, time: attack.second + attack.shotEnd, from: attack.second });
      }
    }
    if (CHANCE_OUTCOMES.has(attack.outcome)) {
      const chance = { type: "chance", side: attack.side, slot: attack.slot, time: attack.second + attack.shotStart, from: attack.second };
      if (attack.style !== "penalty") {
        feed.push(attack.style === "breakaway" ? { ...chance, breakaway: true } : chance);
      }
      if (attack.outcome === "goal") {
        feed.push({
          type: "goal",
          side: attack.side,
          slot: attack.slot,
          assist: assistSlot(attack),
          time: attack.second + attack.shotEnd,
          from: attack.second,
        });
      }
    }
  });
  match.events
    .filter((e) => e.type === "exclusion")
    .forEach((e) => feed.push({ type: "exclusion", side: e.side, slot: e.slot, time: e.second }));
  match.events
    .filter((e) => e.type === "mentality")
    .forEach((e) => feed.push({ type: "mentality", side: e.side, mentality: e.style, time: e.second }));
  return feed;
}

export function scoreAt(match, clock) {
  const goals = matchFeed(match).filter((e) => e.type === "goal" && e.time <= clock);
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