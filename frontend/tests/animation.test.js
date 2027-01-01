import test from "node:test";
import assert from "node:assert/strict";
import {
  BENCH_Y,
  SPRINT,
  STEP,
  frameAt,
  matchFeed,
  metersBetween,
  prepareMatch,
  scoreAt,
  statsAt,
} from "../src/match/animation.js";
import { MENTALITIES, currentMentality } from "../src/match/mentality.js";

function lineup(positions) {
  return positions.map((position, slot) => ({
    slot,
    position,
    player_id: slot + 1,
    first_name: "Test",
    last_name: `Igrac${slot}`,
    rating: 12,
  }));
}

const FOUL_INDEX = 22;
const FOUL = { victim: 2, fouler: 3, restart: [2, 4, 3] };
const DURATIONS = { kept: 2.6, lost: 2.6, missed: 3.2, saved: 3.3, goal: 5, foul: 5.5 };

function buildMatch() {
  const outcomes = ["kept", "missed", "lost", "saved", "kept", "goal", "lost"];
  const styles = ["build", "wing", "build", "long", "build", "build", "counter"];
  const events = [];
  let i = 0;
  for (const halfStart of [0, 120]) {
    const end = halfStart + 120;
    let second = halfStart;
    let kickoff = true;
    let previous = null;
    while (end - second >= 2) {
      let side = i % 3 === 0 ? "away" : "home";
      if (previous && previous.outcome === "goal") {
        side = previous.side === "home" ? "away" : "home";
      }
      let outcome = outcomes[i % outcomes.length];
      const style = styles[i % styles.length];
      let path = [1 + (i % 4), 1 + ((i + 1) % 4)];
      let slot = outcome === "lost" ? 1 + ((i + 2) % 4) : path[path.length - 1];
      if (i === FOUL_INDEX) {
        outcome = "foul";
        slot = FOUL.fouler;
        path = [1, FOUL.victim];
        side = "home";
      }
      if (i === FOUL_INDEX + 1) {
        side = "home";
        path = [FOUL.restart[FOUL.restart.length - 1], 1];
        slot = 1;
      }
      previous = { side, outcome };
      events.push({ second, side, type: "attack", path, slot, outcome, style });
      const duration = Math.min(DURATIONS[outcome] + (i % 3) * 0.2 + (kickoff ? 1 : 0), end - second);
      kickoff = outcome === "goal";
      const next = Math.round((second + duration) * 10) / 10;
      if (outcome === "foul") {
        events.push({ second, side, type: "free_kick", path: FOUL.restart });
        events.push({ second: next, side: "away", type: "exclusion", slot: FOUL.fouler });
      }
      second = next;
      i += 1;
    }
  }
  events.push({ second: 60, side: "home", type: "exclusion", slot: 2 });
  events.sort((a, b) => a.second - b.second);
  return {
    home_lineup: lineup(["GK", "DF", "DF", "MF", "FW"]),
    away_lineup: lineup(["GK", "DF", "MF", "MF", "FW"]),
    events,
  };
}

const match = buildMatch();
const prepared = prepareMatch(match);
const HALF_FRAME = Math.round(120 / STEP);

test("bez postava nema animacije", () => {
  assert.equal(prepareMatch({ ...match, home_lineup: [] }), null);
});

test("igrači nikad ne trče brže od sprinta", () => {
  for (let i = 1; i < prepared.frames.length; i += 1) {
    if (i === HALF_FRAME) {
      continue;
    }
    for (const side of ["home", "away"]) {
      prepared.frames[i].players[side].forEach((point, slot) => {
        const speed = metersBetween(point, prepared.frames[i - 1].players[side][slot]) / STEP;
        assert.ok(speed <= SPRINT + 0.01, `${side} ${slot} trči ${speed.toFixed(2)} m/s`);
      });
    }
  }
});

test("lopta nikad ne leti brže od 35 m/s", () => {
  for (let i = 1; i < prepared.frames.length; i += 1) {
    if (i === HALF_FRAME) {
      continue;
    }
    const speed = metersBetween(prepared.frames[i].ball, prepared.frames[i - 1].ball) / STEP;
    assert.ok(speed <= 35, `lopta ${speed.toFixed(1)} m/s`);
  }
});

test("svi su na terenu, osim isključenog koji stoji pored", () => {
  for (let clock = 0; clock <= 240; clock += 0.5) {
    const frame = frameAt(prepared, clock);
    for (const side of ["home", "away"]) {
      frame.players[side].forEach((point, slot) => {
        assert.ok(point.x >= 0 && point.x <= 100 && point.y <= 100);
        const minY = frame.excluded[side] === slot || point.y < 0 ? BENCH_Y - 1 : 0;
        assert.ok(point.y >= minY, `${side} ${slot} y=${point.y.toFixed(1)} u ${clock}s`);
      });
    }
  }
});

test("isključeni igrač stoji pored terena i posle se vraća", () => {
  assert.ok(frameAt(prepared, 68).players.home[2].y < 0);
  assert.equal(frameAt(prepared, 68).excluded.home, 2);
  assert.ok(frameAt(prepared, 82).players.home[2].y > 0);
  assert.equal(frameAt(prepared, 82).excluded.home, null);
});

function goalAttacks() {
  return match.events.filter((e) => e.type === "attack" && e.outcome === "goal");
}

test("rezultat raste tek kad lopta uđe u gol", () => {
  const firstGoal = prepared.attacks.find((a) => a.outcome === "goal");
  const goalTime = firstGoal.second + firstGoal.shotEnd;
  const before = scoreAt(match, goalTime - 0.1);
  const after = scoreAt(match, goalTime);
  assert.equal(before[firstGoal.side] + 1, after[firstGoal.side]);

  const goals = goalAttacks();
  const final = scoreAt(match, 240);
  assert.equal(final.home + final.away, goals.length);
});

test("posle gola lopta se vraća na centar", () => {
  prepared.attacks.filter((a) => a.outcome === "goal").forEach((goal) => {
    const ball = frameAt(prepared, goal.second + goal.duration - 0.01).ball;
    assert.ok(metersBetween(ball, { x: 50, y: 50 }) < 2, `lopta ${JSON.stringify(ball)}`);
  });
});

test("prenos se računa iz napada", () => {
  const feed = matchFeed(match);
  const shots = match.events.filter((e) => e.type === "attack" && ["goal", "saved", "missed"].includes(e.outcome));
  assert.equal(feed.filter((e) => e.type === "chance").length, shots.length);
  assert.equal(feed.filter((e) => e.type === "goal").length, goalAttacks().length);
  assert.equal(feed.filter((e) => e.type === "exclusion").length, 2);
});

test("isti podaci daju istu utakmicu", () => {
  const again = prepareMatch(buildMatch());
  for (const clock of [0, 33.3, 120, 239.9]) {
    assert.deepEqual(frameAt(again, clock), frameAt(prepared, clock));
  }
});

test("protivnik uglavnom oduzima loptu iz blizine, a ne dodavanjem", () => {
  const lost = prepared.attacks.filter((attack) => attack.outcome === "lost");
  const far = lost.filter((attack) => {
    const frame = frameAt(prepared, attack.second + attack.shotStart);
    const rival = attack.side === "home" ? "away" : "home";
    const tackler = frame.players[rival][attack.slot];
    const victim = frame.players[attack.side][attack.path[attack.path.length - 1]];
    return metersBetween(tackler, victim) >= 4;
  });
  assert.ok(far.length / lost.length <= 0.15, `daleko u ${far.length} od ${lost.length} oduzimanja`);
});

test("kod zadržanog poseda lopta ostaje kod istog tima", () => {
  prepared.attacks
    .filter((attack) => attack.outcome === "kept")
    .forEach((attack) => {
      const frame = frameAt(prepared, attack.second + attack.duration - 0.2);
      const holder = frame.players[attack.side][attack.slot];
      assert.ok(metersBetween(frame.ball, holder) < 1, `lopta ${metersBetween(frame.ball, holder).toFixed(1)} m od igrača`);
      assert.deepEqual(frame.carrier, { side: attack.side, slot: attack.slot });
    });
});

function localX(point, side) {
  return side === "home" ? point.x : 100 - point.x;
}

function sampleTimes() {
  const times = [];
  prepared.attacks.forEach((attack) => {
    if (attack.outcome === "goal") {
      return;
    }
    for (let t = attack.second + 1; t < attack.second + attack.duration; t += 0.5) {
      times.push({ t, attack });
    }
  });
  return times;
}

test("branioci uglavnom ostaju do centra terena", () => {
  const xs = [];
  sampleTimes().forEach(({ t, attack }) => {
    const frame = frameAt(prepared, t);
    ["home", "away"].forEach((side) => {
      match[`${side}_lineup`].forEach((entry) => {
        const shooter = side === attack.side && entry.slot === attack.slot && attack.outcome !== "kept" && attack.outcome !== "lost";
        if (entry.position === "DF" && frame.excluded[side] !== entry.slot && !shooter) {
          xs.push(localX(frame.players[side][entry.slot], side));
        }
      });
    });
  });
  const deep = xs.filter((x) => x > 62).length / xs.length;
  assert.ok(deep < 0.05, `branilac preko 62% terena u ${(deep * 100).toFixed(1)}% trenutaka`);
});

test("napadači se u odbrani vraćaju samo do centra", () => {
  const xs = [];
  sampleTimes().forEach(({ t, attack }) => {
    if (t < attack.second + 2) {
      return;
    }
    const side = attack.side === "home" ? "away" : "home";
    const frame = frameAt(prepared, t);
    match[`${side}_lineup`].forEach((entry) => {
      const tackler = attack.outcome === "lost" && entry.slot === attack.slot;
      if (entry.position === "FW" && !tackler) {
        xs.push(localX(frame.players[side][entry.slot], side));
      }
    });
  });
  const low = xs.filter((x) => x < 40).length / xs.length;
  assert.ok(low < 0.05, `napadač ispod 40% terena u ${(low * 100).toFixed(1)}% trenutaka`);
});

test("kod zadržanog poseda protivnik uglavnom zatvara igrača sa loptom", () => {
  const kept = prepared.attacks.filter((attack) => attack.outcome === "kept" && !attack.halfStart);
  const open = kept.filter((attack) => {
    const frame = frameAt(prepared, attack.second + attack.duration - 0.2);
    const carrier = frame.players[attack.side][attack.slot];
    const rival = attack.side === "home" ? "away" : "home";
    return Math.min(...frame.players[rival].slice(1).map((p) => metersBetween(p, carrier))) >= 3.5;
  });
  assert.ok(open.length / kept.length <= 0.15, `slobodan u ${open.length} od ${kept.length} akcija`);
});

test("čuvar je između napadača i svog gola dok tim drži loptu", () => {
  let wrong = 0;
  let total = 0;
  prepared.attacks.forEach((attack, index) => {
    const previous = prepared.attacks[index - 1];
    if (!previous || previous.side !== attack.side || previous.outcome !== "kept" || attack.outcome === "goal") {
      return;
    }
    const defending = attack.side === "home" ? "away" : "home";
    for (let t = attack.second + 0.5; t < attack.second + attack.shotStart; t += 0.5) {
      const frame = frameAt(prepared, t);
      Object.entries(prepared.marks[defending]).forEach(([guard, marked]) => {
        if (frame.excluded[defending] === Number(guard) || frame.excluded[attack.side] === marked) {
          return;
        }
        const guardX = localX(frame.players[defending][guard], defending);
        const markedX = localX(frame.players[attack.side][marked], defending);
        if (prepared.teams[defending].formation[guard].position === "FW" && markedX < 44) {
          return;
        }
        total += 1;
        if (guardX > markedX + 1) {
          wrong += 1;
        }
      });
    }
  });
  assert.ok(total > 0);
  assert.ok(wrong / total < 0.05, `čuvar na pogrešnoj strani u ${((wrong / total) * 100).toFixed(1)}% trenutaka`);
});

test("posle centaršuta šuter puca iz prve", () => {
  prepared.attacks
    .filter((attack) => attack.style === "wing" && attack.outcome !== "kept" && attack.outcome !== "lost")
    .forEach((attack) => {
      const before = frameAt(prepared, attack.second + attack.shotStart - 0.5);
      const shooter = before.players[attack.side][attack.slot];
      assert.ok(metersBetween(before.ball, shooter) > 1, `šuter već ima loptu u ${attack.second}s`);
    });
});

test("posle gola igra počinje sa centra", () => {
  prepared.attacks.forEach((attack, index) => {
    const previous = prepared.attacks[index - 1];
    if (!previous || previous.outcome !== "goal" || attack.halfStart) {
      return;
    }
    const frame = frameAt(prepared, attack.second + 0.05);
    assert.ok(metersBetween(frame.ball, { x: 50, y: 50 }) < 2.5, `lopta daleko od centra u ${attack.second}s`);
    const nearest = Math.min(...frame.players[attack.side].slice(1).map((p) => metersBetween(p, frame.ball)));
    assert.ok(nearest < 2.5, `niko ne izvodi početni udarac u ${attack.second}s`);
  });
});

test("posle odbrane i gol-auta golman dodaje saigraču", () => {
  let checked = 0;
  prepared.attacks.forEach((attack, index) => {
    const previous = prepared.attacks[index - 1];
    if (!previous || !["saved", "missed"].includes(previous.outcome) || previous.side === attack.side || attack.halfStart) {
      return;
    }
    checked += 1;
    const frame = frameAt(prepared, attack.second + 0.1);
    assert.ok(metersBetween(frame.ball, frame.players[attack.side][0]) < 0.5, `lopta nije kod golmana u ${attack.second}s`);
    assert.deepEqual(frame.carrier, { side: attack.side, slot: 0 });
  });
  assert.ok(checked > 0);
});

function speedAt(side, slot, clock) {
  const a = frameAt(prepared, clock - STEP).players[side][slot];
  const b = frameAt(prepared, clock).players[side][slot];
  return metersBetween(a, b) / STEP;
}

function foulAttack() {
  return prepared.attacks.find((attack) => attack.outcome === "foul");
}

FOUL.second = foulAttack().second;

test("kod faula igrač uleti u nosioca lopte", () => {
  const { contact } = foulAttack();
  assert.ok(contact >= 2 && contact <= 3.01, `kontakt u ${contact}s`);
  const frame = frameAt(prepared, FOUL.second + contact + 0.65);
  const gap = metersBetween(frame.players.away[FOUL.fouler], frame.players.home[FOUL.victim]);
  assert.ok(gap < 1.5, `razmak pri kontaktu ${gap.toFixed(1)} m`);
});

test("posle faula svi stanu", () => {
  const { contact } = foulAttack();
  for (const side of ["home", "away"]) {
    [0, 1, 2, 3, 4].forEach((slot) => {
      const speed = speedAt(side, slot, FOUL.second + contact + 0.75);
      assert.ok(speed < 1, `${side} ${slot} trči ${speed.toFixed(1)} m/s posle faula`);
    });
  }
});

test("faulirani izvodi slobodan udarac sa mesta faula", () => {
  const { contact } = foulAttack();
  const atContact = frameAt(prepared, FOUL.second + contact);
  const kick = frameAt(prepared, FOUL.second + contact + 0.9);
  assert.deepEqual(kick.carrier, { side: "home", slot: FOUL.victim });
  assert.ok(metersBetween(kick.ball, atContact.ball) < 1, "lopta se pomerila pre slobodnog udarca");
  const end = frameAt(prepared, FOUL.second + foulAttack().duration - 0.05);
  const last = FOUL.restart[FOUL.restart.length - 1];
  assert.deepEqual(end.carrier, { side: "home", slot: last });
  assert.ok(metersBetween(end.ball, end.players.home[last]) < 1);
});

test("igrač koji je faulirao polako odlazi na klupu", () => {
  const { contact, duration } = foulAttack();
  for (let t = FOUL.second + contact + 1; t < FOUL.second + duration; t += 0.2) {
    assert.equal(frameAt(prepared, t).excluded.away, FOUL.fouler);
    assert.ok(speedAt("away", FOUL.fouler, t) <= 1.5 + 0.01);
  }
  assert.ok(frameAt(prepared, FOUL.second + 15).players.away[FOUL.fouler].y < 0);
  assert.ok(frameAt(prepared, FOUL.second + duration + 18).players.away[FOUL.fouler].y > 0);
});

test("akcije traju različito, a poluvreme počinje na 120", () => {
  const durations = new Set(prepared.attacks.map((a) => a.duration.toFixed(1)));
  assert.ok(durations.size > 3);
  assert.ok(prepared.attacks.some((a) => a.second === 120 && a.halfStart));
  prepared.attacks.forEach((a) => {
    assert.ok(a.shotStart > a.arrive);
    if (["goal", "saved", "missed"].includes(a.outcome)) {
      assert.ok(a.shotEnd <= a.duration);
    }
  });
});

test("prenos prati vreme šuta svake akcije", () => {
  const feed = matchFeed(match).filter((e) => e.type === "goal");
  const goals = prepared.attacks.filter((a) => a.outcome === "goal");
  assert.deepEqual(
    feed.map((e) => e.time),
    goals.map((a) => a.second + a.shotEnd)
  );
});

function buildReboundMatch() {
  const plan = [
    { outcome: "kept" },
    { outcome: "blocked", ball_to: "rival" },
    { outcome: "saved", ball_to: "mate", style: "rebound" },
    { outcome: "blocked", ball_to: "mate" },
    { outcome: "saved", ball_to: "rival", style: "counter" },
    { outcome: "saved", ball_to: "out", style: "rebound" },
    { outcome: "blocked", ball_to: "out" },
    { outcome: "saved", ball_to: "keeper" },
    { outcome: "missed" },
  ];
  const events = [];
  let side = "home";
  for (let i = 0; i < 72; i += 1) {
    const { outcome, ball_to = null, style = "build" } = plan[i % plan.length];
    const path = [1 + (i % 4), 1 + ((i + 1) % 4)];
    if (i === 36) {
      side = "away";
    }
    events.push({ second: Math.round(i * 33.3) / 10, side, type: "attack", path, slot: path[1], outcome, style, ball_to });
    if (i === 36) {
      events[events.length - 1].second = 120;
    }
    if (!["rival", "out"].includes(ball_to) && outcome !== "kept") {
      side = side === "home" ? "away" : "home";
    }
  }
  return { ...match, events };
}

const rebounds = prepareMatch(buildReboundMatch());
const looseAttacks = rebounds.attacks.filter((a) => ["mate", "rival", "out"].includes(a.ball_to) && a.receiver);

test("blokiran šut staje kod protivnika", () => {
  const blocked = rebounds.attacks.filter((a) => a.outcome === "blocked");
  assert.ok(blocked.length > 0);
  const far = blocked.filter((attack) => {
    const frame = frameAt(rebounds, attack.second + attack.shotEnd);
    const rival = attack.side === "home" ? "away" : "home";
    return Math.min(...frame.players[rival].slice(1).map((p) => metersBetween(p, frame.ball))) >= 2;
  });
  assert.ok(far.length / blocked.length <= 0.15, `daleko u ${far.length} od ${blocked.length} blokova`);
});

test("odbijena lopta ide igraču koji nastavlja akciju", () => {
  const caught = looseAttacks.filter((a) => a.collected !== undefined);
  assert.ok(caught.length > 0);
  caught.forEach((attack) => {
    const frame = frameAt(rebounds, attack.second + attack.duration - 0.05);
    assert.deepEqual(frame.carrier, attack.receiver);
    assert.ok(metersBetween(frame.ball, frame.players[attack.receiver.side][attack.receiver.slot]) < 1);
  });
});

test("golman ne dodaje loptu koju nije uhvatio", () => {
  rebounds.attacks.forEach((attack, index) => {
    const previous = rebounds.attacks[index - 1];
    if (previous && looseAttacks.includes(previous)) {
      assert.equal(attack.fromKeeper, false);
    }
  });
  assert.ok(rebounds.attacks.some((a) => a.fromKeeper));
});

test("lopta van terena stane uz liniju", () => {
  const outs = looseAttacks.filter((a) => a.ball_to === "out");
  assert.ok(outs.length > 0);
  outs.forEach((attack) => {
    const { ball } = frameAt(rebounds, attack.second + attack.duration - 0.05);
    assert.ok(ball.x < 2 || ball.x > 98 || ball.y < 2 || ball.y > 98, `lopta ${JSON.stringify(ball)}`);
  });
});

test("odbici ne ubrzavaju igrače ni loptu", () => {
  for (let i = 1; i < rebounds.frames.length; i += 1) {
    if (i === HALF_FRAME) {
      continue;
    }
    const [now, before] = [rebounds.frames[i], rebounds.frames[i - 1]];
    assert.ok(metersBetween(now.ball, before.ball) / STEP <= 35);
    for (const side of ["home", "away"]) {
      now.players[side].forEach((point, slot) => {
        assert.ok(metersBetween(point, before.players[side][slot]) / STEP <= SPRINT + 0.01);
        assert.ok(point.x >= 0 && point.x <= 100 && point.y <= 100);
      });
    }
  }
});

test("blokiran šut nije šansa u prenosu", () => {
  const events = buildReboundMatch().events;
  const expected = events.filter((e) => ["saved", "missed", "goal"].includes(e.outcome)).length;
  assert.equal(matchFeed({ events }).filter((e) => e.type === "chance").length, expected);
});

function buildSetPieceMatch() {
  const plan = [
    { outcome: "saved", ball_to: "corner", time: 3.2 },
    { outcome: "goal", style: "corner", time: 7.5 },
    { outcome: "kept", ball_to: "kick_in", time: 3.6 },
    { outcome: "kept", time: 4.4 },
    { outcome: "blocked", ball_to: "corner", time: 3.2 },
    { outcome: "lost", ball_to: "keeper", style: "corner", slot: 0, time: 5.1 },
    { outcome: "blocked", ball_to: "kick_in", time: 3.2 },
    { outcome: "saved", ball_to: "corner", time: 5 },
    { outcome: "kept", style: "corner", time: 5.1 },
    { outcome: "saved", ball_to: "corner", time: 3.2 },
    { outcome: "lost", style: "corner", slot: 1, time: 5.1 },
  ];
  const events = [];
  let side = "home";
  let i = 0;
  for (const start of [0, 120]) {
    let second = start;
    while (start + 120 - second >= 8) {
      const { outcome, ball_to = null, style = "build", slot, time } = plan[i % plan.length];
      const path = [1 + (i % 4), 1 + ((i + 1) % 4)];
      events.push({ second, side, type: "attack", path, slot: slot ?? path[1], outcome, style, ball_to });
      if (outcome !== "kept" && !["corner", "kick_in"].includes(ball_to)) {
        side = side === "home" ? "away" : "home";
      }
      second = Math.round((second + time) * 10) / 10;
      i += 1;
    }
  }
  return { ...match, events };
}

const setPieces = prepareMatch(buildSetPieceMatch());
const corners = setPieces.attacks.filter((a) => a.setPiece === "corner");
const kickIns = setPieces.attacks.filter((a) => a.setPiece === "kick_in");

test("izvođač dođe po loptu i izvede korner iz ugla", () => {
  assert.ok(corners.length > 5);
  const wrong = corners.filter((attack) => {
    const frame = frameAt(setPieces, attack.second + attack.arrive - 0.05);
    const taker = frame.players[attack.side][attack.path[0]];
    const inCorner = localX(taker, attack.side) > 94 && Math.min(taker.y, 100 - taker.y) < 12;
    return !inCorner || metersBetween(frame.ball, taker) > 1;
  });
  assert.ok(wrong.length / corners.length <= 0.15, `pogrešno u ${wrong.length} od ${corners.length} kornera`);
});

test("na korneru jedan igrač ostaje oko centra", () => {
  corners.forEach((attack) => {
    const frame = frameAt(setPieces, attack.second + attack.arrive);
    const resting = frame.players[attack.side].filter(
      (point, slot) => slot !== 0 && !attack.path.includes(slot) && localX(point, attack.side) < 62
    );
    assert.ok(resting.length >= 1, `niko nije ostao u ${attack.second}s`);
  });
});

test("aut se izvodi sa bočne linije", () => {
  assert.ok(kickIns.length > 2);
  const wrong = kickIns.filter((attack) => {
    const frame = frameAt(setPieces, attack.second + attack.arrive - 0.05);
    const taker = frame.players[attack.side][attack.path[0]];
    return Math.min(taker.y, 100 - taker.y) > 10 || metersBetween(frame.ball, taker) > 1;
  });
  assert.ok(wrong.length / kickIns.length <= 0.15, `pogrešno u ${wrong.length} od ${kickIns.length} autova`);
});

test("lopta izađe tik preko linije", () => {
  setPieces.attacks
    .filter((a) => ["corner", "kick_in"].includes(a.ball_to) && a.receiver)
    .forEach((attack) => {
      const { ball } = frameAt(setPieces, attack.second + attack.duration - 0.05);
      const out = attack.ball_to === "corner" ? localX(ball, attack.side) - 100 : Math.max(-ball.y, ball.y - 100);
      assert.ok(out > 0 && out < 3, `lopta ${JSON.stringify(ball)} u ${attack.second}s`);
    });
});

test("golman koji uhvati korner izvodi loptu", () => {
  const caught = corners.filter((a) => a.outcome === "lost" && a.slot === 0);
  assert.ok(caught.length > 0);
  caught.forEach((attack) => {
    const next = setPieces.attacks[attack.index + 1];
    assert.ok(!next || next.halfStart || next.fromKeeper);
  });
});

test("prekidi ne ubrzavaju igrače ni loptu", () => {
  for (let i = 1; i < setPieces.frames.length; i += 1) {
    if (i === HALF_FRAME) {
      continue;
    }
    const [now, before] = [setPieces.frames[i], setPieces.frames[i - 1]];
    assert.ok(metersBetween(now.ball, before.ball) / STEP <= 35);
    for (const side of ["home", "away"]) {
      now.players[side].forEach((point, slot) => {
        assert.ok(metersBetween(point, before.players[side][slot]) / STEP <= SPRINT + 0.01);
        assert.ok(point.x >= 0 && point.x <= 100 && point.y <= 100);
      });
    }
  }
});

test("korner se vidi u prenosu", () => {
  const feed = matchFeed(buildSetPieceMatch()).filter((e) => e.type === "corner");
  assert.equal(feed.length, corners.length);
});

function buildBreakawayMatch() {
  const plan = [
    { outcome: "kept", time: 2.6 },
    { outcome: "lost", slot: 2, time: 2.6 },
    { outcome: "goal", style: "breakaway", time: 5.8 },
    { outcome: "kept", time: 3.6 },
    { outcome: "missed", time: 3.2 },
    { outcome: "kept", time: 2.6 },
    { outcome: "lost", slot: 3, time: 2.6 },
    { outcome: "kept", style: "counter", time: 2.6 },
    { outcome: "saved", style: "counter", time: 3.2 },
    { outcome: "saved", style: "breakaway", time: 4 },
    { outcome: "lost", slot: 4, time: 2.6 },
    { outcome: "missed", style: "counter", time: 3.2 },
  ];
  const events = [];
  let side = "home";
  let i = 0;
  for (const start of [0, 120]) {
    let second = start;
    let first = null;
    while (start + 120 - second >= 6) {
      const { outcome, style = "build", slot, time } = plan[i % plan.length];
      const from = first ?? 1 + (i % 4);
      const path = [from, 1 + (from % 4)];
      events.push({ second, side, type: "attack", path, slot: slot ?? path[1], outcome, style });
      first = outcome === "kept" ? path[1] : slot ?? null;
      if (outcome !== "kept") {
        side = side === "home" ? "away" : "home";
      }
      second = Math.round((second + time) * 10) / 10;
      i += 1;
    }
  }
  return { ...match, events };
}

const chances = prepareMatch(buildBreakawayMatch());

function isAlone(frame, side, slot) {
  const runner = frame.players[side][slot];
  const rivals = frame.players[side === "home" ? "away" : "home"].slice(1);
  return !rivals.some(
    (rival) => localX(rival, side) > localX(runner, side) - 1 && (Math.abs(rival.y - runner.y) * 20) / 100 < 6
  );
}

test("u šansi 1 na 1 igrač je sam pred golmanom", () => {
  const breakaways = chances.attacks.filter((a) => a.style === "breakaway" && !a.halfStart);
  assert.ok(breakaways.length > 5);
  const wrong = breakaways.filter((attack) => {
    const frame = frameAt(chances, attack.second + attack.shotStart);
    return !isAlone(frame, attack.side, attack.slot) || localX(frame.players[attack.side][attack.slot], attack.side) < 60;
  });
  assert.ok(wrong.length / breakaways.length <= 0.15, `pogrešno u ${wrong.length} od ${breakaways.length} šansi`);
});

test("golman istrči u šansi 1 na 1", () => {
  chances.attacks
    .filter((a) => a.style === "breakaway")
    .forEach((attack) => {
      const rival = attack.side === "home" ? "away" : "home";
      const keeper = frameAt(chances, attack.second + attack.shotStart).players[rival][0];
      assert.ok(localX(keeper, rival) > 7, `golman na ${localX(keeper, rival).toFixed(1)}%`);
    });
});

test("u ostalim šutevima čuvar uglavnom nije pobeđen", () => {
  const shots = chances.attacks.filter(
    (a) => a.style !== "breakaway" && ["goal", "saved", "missed"].includes(a.outcome)
  );
  const alone = shots.filter((attack) => {
    const frame = frameAt(chances, attack.second + attack.shotStart);
    return localX(frame.players[attack.side][attack.slot], attack.side) > 60 && isAlone(frame, attack.side, attack.slot);
  });
  assert.ok(alone.length / shots.length <= 0.15, `sam u ${alone.length} od ${shots.length} šuteva`);
});

test("šansa 1 na 1 je označena u prenosu", () => {
  const events = buildBreakawayMatch().events;
  const marked = matchFeed({ events }).filter((e) => e.type === "chance" && e.breakaway);
  assert.equal(marked.length, events.filter((e) => e.style === "breakaway").length);
});

test("1 na 1 ne ubrzava igrače ni loptu", () => {
  for (let i = 1; i < chances.frames.length; i += 1) {
    if (i === HALF_FRAME) {
      continue;
    }
    const [now, before] = [chances.frames[i], chances.frames[i - 1]];
    assert.ok(metersBetween(now.ball, before.ball) / STEP <= 35);
    for (const side of ["home", "away"]) {
      now.players[side].forEach((point, slot) => {
        assert.ok(metersBetween(point, before.players[side][slot]) / STEP <= SPRINT + 0.01);
      });
    }
  }
});

function buildPenaltyMatch() {
  const plan = [
    { outcome: "kept", time: 2.6 },
    { outcome: "penalty", style: "wing", slot: 1, time: 4.4 },
    { outcome: "goal", style: "penalty", time: 7.5 },
    { outcome: "lost", slot: 2, time: 2.6 },
    { outcome: "penalty", style: "counter", slot: 2, time: 4.2 },
    { outcome: "saved", style: "penalty", ball_to: "keeper", time: 5.7 },
    { outcome: "lost", slot: 3, time: 2.6 },
    { outcome: "penalty", style: "breakaway", slot: 1, time: 4.6 },
    { outcome: "missed", style: "penalty", time: 5.7 },
  ];
  const events = [];
  let side = "home";
  let i = 0;
  for (const start of [0, 120]) {
    let second = start;
    while (start + 120 - second >= 13) {
      const { outcome, style = "build", slot, time, ball_to = null } = plan[i % plan.length];
      const path = style === "penalty" ? [4] : [1 + (i % 3), 2 + (i % 3)];
      events.push({ second, side, type: "attack", path, slot: slot ?? path[path.length - 1], outcome, style, ball_to });
      const next = Math.round((second + time) * 10) / 10;
      if (outcome === "penalty" && i % 27 === 1) {
        events.push({ second: next, side: side === "home" ? "away" : "home", type: "exclusion", slot });
      }
      if (!["kept", "penalty"].includes(outcome)) {
        side = side === "home" ? "away" : "home";
      }
      second = next;
      i += 1;
    }
  }
  return { ...match, events };
}

const penaltyMatch = prepareMatch(buildPenaltyMatch());
const penalties = penaltyMatch.attacks.filter((a) => a.style === "penalty");

test("faul za penal se desi blizu gola", () => {
  const fouls = penaltyMatch.attacks.filter((a) => a.outcome === "penalty");
  assert.ok(fouls.length > 5);
  const wrong = fouls.filter((attack) => {
    const frame = frameAt(penaltyMatch, attack.second + attack.duration - 0.05);
    const victim = frame.players[attack.side][attack.path[attack.path.length - 1]];
    const fouler = frame.players[attack.side === "home" ? "away" : "home"][attack.slot];
    return localX(victim, attack.side) < 65 || metersBetween(victim, fouler) > 4;
  });
  assert.ok(wrong.length / fouls.length <= 0.25, `pogrešno u ${wrong.length} od ${fouls.length} faulova`);
});

test("na penalu su ispred gola samo izvođač i golman", () => {
  penalties.forEach((attack) => {
    const frame = frameAt(penaltyMatch, attack.second + attack.shotStart);
    const rival = attack.side === "home" ? "away" : "home";
    const taker = frame.players[attack.side][attack.slot];
    assert.ok(metersBetween(taker, frame.ball) < 1.2, `izvođač ${metersBetween(taker, frame.ball).toFixed(1)} m od lopte`);
    assert.ok(Math.abs(localX(frame.ball, attack.side) - 86) < 1);
    assert.ok(localX(frame.players[rival][0], rival) < 4);
    [attack.side, rival].forEach((side) => {
      frame.players[side].forEach((point, slot) => {
        if (slot !== 0 && !(side === attack.side && slot === attack.slot)) {
          assert.ok(localX(point, attack.side) < 80, `${side} ${slot} na ${localX(point, attack.side).toFixed(1)}%`);
        }
      });
    });
  });
});

test("neiskorišćen penal golman odbrani ili lopta ode pored gola", () => {
  const check = (outcome, verify) => {
    const found = penalties.filter((a) => a.outcome === outcome);
    assert.ok(found.length > 0);
    found.forEach((attack) => {
      const frame = frameAt(penaltyMatch, attack.second + attack.shotEnd);
      verify(frame, frame.players[attack.side === "home" ? "away" : "home"][0], attack);
    });
  };
  check("saved", (frame, keeper) => assert.ok(metersBetween(frame.ball, keeper) < 1));
  check("missed", (frame, keeper, attack) => {
    assert.ok(localX(frame.ball, attack.side) > 97);
    assert.ok(Math.abs(frame.ball.y - 50) > 13, `lopta na ${frame.ball.y.toFixed(1)}%`);
    assert.ok(metersBetween(frame.ball, keeper) > 2);
  });
  check("goal", (frame, keeper, attack) => {
    assert.ok(localX(frame.ball, attack.side) > 97 && Math.abs(frame.ball.y - 50) < 12);
    assert.ok(metersBetween(frame.ball, keeper) > 1);
  });
});

test("penal se vidi u prenosu", () => {
  const feed = matchFeed(buildPenaltyMatch());
  const count = (type) => feed.filter((e) => e.type === type).length;
  assert.equal(count("penalty"), penalties.length);
  for (const outcome of ["saved", "missed"]) {
    assert.ok(count(`penalty_${outcome}`) > 0);
    assert.equal(count(`penalty_${outcome}`), penalties.filter((a) => a.outcome === outcome).length);
  }
  assert.equal(count("chance"), 0);
});

test("penal ne ubrzava igrače ni loptu", () => {
  for (let i = 1; i < penaltyMatch.frames.length; i += 1) {
    if (i === HALF_FRAME) {
      continue;
    }
    const [now, before] = [penaltyMatch.frames[i], penaltyMatch.frames[i - 1]];
    assert.ok(metersBetween(now.ball, before.ball) / STEP <= 35);
    for (const side of ["home", "away"]) {
      now.players[side].forEach((point, slot) => {
        assert.ok(metersBetween(point, before.players[side][slot]) / STEP <= SPRINT + 0.01);
      });
    }
  }
});

test("statistika na kraju odgovara događajima", () => {
  const { events } = buildPenaltyMatch();
  const stats = statsAt({ events }, 240);
  const count = (side, test) => events.filter((e) => e.type === "attack" && e.side === side && test(e)).length;
  for (const side of ["home", "away"]) {
    const rival = side === "home" ? "away" : "home";
    assert.equal(stats[side].shots, count(side, (e) => ["goal", "saved", "missed", "blocked"].includes(e.outcome)));
    assert.equal(stats[side].onTarget, count(side, (e) => ["goal", "saved"].includes(e.outcome)));
    assert.equal(stats[side].fouls, count(rival, (e) => ["foul", "penalty"].includes(e.outcome)));
  }
  assert.equal(stats.home.possession + stats.away.possession, 100);
});

test("statistika ne otkriva ono što se još nije desilo", () => {
  const start = statsAt(match, 0);
  assert.equal(start.home.shots + start.away.shots, 0);
  assert.equal(start.home.possession, 50);
  let previous = 0;
  for (let clock = 0; clock <= 240; clock += 5) {
    const stats = statsAt(match, clock);
    const goals = scoreAt(match, clock);
    assert.ok(stats.home.onTarget >= goals.home && stats.away.onTarget >= goals.away);
    assert.ok(stats.home.shots + stats.away.shots >= previous);
    previous = stats.home.shots + stats.away.shots;
  }
});

test("prenos zna strelca i asistenta", () => {
  const goals = matchFeed(match).filter((e) => e.type === "goal");
  goalAttacks().forEach((attack, index) => {
    assert.equal(goals[index].slot, attack.slot);
    assert.equal(goals[index].assist, attack.path[attack.path.length - 2]);
  });
  const penaltyGoals = matchFeed(buildPenaltyMatch()).filter((e) => e.type === "goal");
  assert.ok(penaltyGoals.length > 0 && penaltyGoals.every((e) => e.assist === null));
});

test("trenutna taktika je poslednja promena", () => {
  const change = (second, side, style) => ({ second, side, type: "mentality", style });
  const game = { home_mentality: "control", away_mentality: "defense", events: [change(50, "home", "attack"), change(120, "home", "defense")] };
  assert.equal(currentMentality(game, "home"), "defense");
  assert.equal(currentMentality(game, "away"), "defense");
  assert.equal(currentMentality({ ...game, events: [] }, "home"), "control");
  assert.equal(matchFeed(game).filter((e) => e.type === "mentality").length, 2);
  assert.equal(MENTALITIES.length, 3);
});


test("izmena: novi igrač ulazi kod centra, stari odlazi na klupu", () => {
  const second = match.events.find((e) => e.type === "attack" && e.second > 30).second;
  const changed = prepareMatch({ ...match, substitutions: [{ side: "home", slot: 4, second }] });
  const start = frameAt(changed, second);
  assert.ok(Math.abs(start.players.home[4].x - 50) < 1);
  assert.equal(start.leaving.length, 1);
  assert.ok(metersBetween(start.leaving[0], frameAt(prepared, second).players.home[4]) < 0.5);
  assert.ok(frameAt(changed, second + 2.4).leaving[0].y < 2);
  assert.equal(frameAt(changed, second + 3).leaving.length, 0);
  assert.deepEqual(frameAt(changed, second - 1).players, frameAt(prepared, second - 1).players);
  for (let clock = second; clock < second + 5; clock += STEP) {
    const from = frameAt(changed, clock).players.home[4];
    const to = frameAt(changed, clock + STEP).players.home[4];
    assert.ok(metersBetween(from, to) <= SPRINT * STEP + 0.05);
  }
});
