import test from "node:test";
import assert from "node:assert/strict";
import { applyFormation, canSwap, placeMark, placeOf, ratingAt, shownRatingAt, swapPlayers } from "../src/match/lineup.js";

const squad = [
  { id: 1, position: "GK", rating: 14 },
  { id: 2, position: "GK", rating: 9 },
  { id: 3, position: "DF", rating: 15 },
  { id: 4, position: "DF", rating: 13 },
  { id: 5, position: "DF", rating: 11 },
  { id: 6, position: "MF", rating: 16 },
  { id: 7, position: "MF", rating: 12 },
  { id: 8, position: "FW", rating: 18 },
  { id: 9, position: "FW", rating: 2 },
];
const byId = (id) => squad.find((player) => player.id === id);
const requirements = { GK: 1, DF: 2, MF: 1, FW: 1 };
const lineup = applyFormation(squad, [], requirements);

test("ocena pada 3 za jednu liniju i 5 za dve, najmanje na 1", () => {
  assert.equal(ratingAt(byId(3), "DF"), 15);
  assert.equal(ratingAt(byId(3), "MF"), 12);
  assert.equal(ratingAt(byId(3), "FW"), 10);
  assert.equal(ratingAt(byId(9), "DF"), 1);
  assert.equal(ratingAt(byId(1), "GK"), 14);
  assert.equal(placeMark("MF", "FW"), "yellow");
  assert.equal(placeMark("FW", "DF"), "red");
  assert.equal(placeMark("GK", "GK"), null);
});

test("formacija bira najbolje na njihovim mestima", () => {
  assert.deepEqual(lineup.map((entry) => entry.id), [1, 3, 4, 6, 8]);
  assert.ok(lineup.every((entry) => byId(entry.id).position === entry.position));
});

test("formacija popunjava prazno mesto igracem van pozicije", () => {
  const thin = squad.filter((player) => player.position !== "MF");
  const result = applyFormation(thin, [], requirements);
  assert.equal(result.length, 5);
  assert.equal(result.find((entry) => entry.position === "MF").id, 5);
});

test("dva igraca iz postave menjaju mesta", () => {
  const swapped = swapPlayers(lineup, 3, 8);
  assert.equal(placeOf(swapped, 3), "FW");
  assert.equal(placeOf(swapped, 8), "DF");
  assert.equal(swapped.length, 5);
});

test("rezerva preuzima mesto igraca iz postave", () => {
  const swapped = swapPlayers(lineup, 7, 8);
  assert.equal(placeOf(swapped, 7), "FW");
  assert.equal(placeOf(swapped, 8), null);
});

test("golman se menja samo sa golmanom", () => {
  assert.equal(canSwap(lineup, byId(1), byId(2)), true);
  assert.equal(canSwap(lineup, byId(1), byId(5)), false);
  assert.equal(canSwap(lineup, byId(2), byId(3)), false);
  assert.equal(canSwap(lineup, byId(1), byId(3)), false);
});

test("zamena bez efekta nije ponudjena", () => {
  assert.equal(canSwap(lineup, byId(3), byId(4)), false);
  assert.equal(canSwap(lineup, byId(5), byId(7)), false);
  assert.equal(canSwap(lineup, byId(3), byId(8)), true);
});

test("prikazana ocena ukljucuje mesto i umor", () => {
  const player = { id: 20, position: "DF", rating: 15, fitness: 60 };
  assert.equal(shownRatingAt(player, "DF"), 13);
  assert.equal(shownRatingAt(player, "FW"), 9);
  assert.equal(shownRatingAt({ ...player, fitness: 100 }, "DF"), 15);
});

test("formacija odmara umornog igraca", () => {
  const tired = squad.map((player) => (player.id === 8 ? { ...player, fitness: 0 } : player));
  tired.push({ id: 10, position: "FW", rating: 15, fitness: 100 });
  const result = applyFormation(tired, [], requirements);
  assert.equal(result.find((entry) => entry.position === "FW").id, 10);
});
