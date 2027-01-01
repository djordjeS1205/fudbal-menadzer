import test from "node:test";
import assert from "node:assert/strict";
import { benchFor, fitnessAt, namesAt, playerAt, substitutionFeed, teamAt } from "../src/match/squad.js";

const lineup = ["GK", "DF", "DF", "MF", "FW"].map((position, slot) => ({
  slot, position, player_id: slot + 1, last_name: `Igrac${slot}`, rating: 14, fitness: 100,
}));
const entering = {
  side: "home", slot: 4, position: "FW", player_id: 10, last_name: "Novi", rating: 15, fitness: 90, requested: 50, second: 60,
};
const match = {
  home_lineup: lineup,
  away_lineup: lineup.map((entry) => ({ ...entry, player_id: entry.player_id + 100 })),
  home_mentality: "control",
  away_mentality: "defense",
  events: [{ type: "mentality", side: "home", second: 120, style: "attack" }],
  substitutions: [entering],
};

test("izmena menja ime od trenutka ulaska", () => {
  assert.equal(playerAt(match, "home", 4, 59.9).last_name, "Igrac4");
  assert.equal(playerAt(match, "home", 4, 60).last_name, "Novi");
  assert.equal(namesAt(match, 100).home[4], "Novi");
  assert.equal(namesAt(match, 100).away[4], "Igrac4");
  const [item] = substitutionFeed(match);
  assert.deepEqual([item.playerIn, item.playerOut, item.time], ["Novi", "Igrac4", 60]);
});

test("zakazana izmena se vidi dok se ne sprovede", () => {
  assert.equal(teamAt(match, "home", 55)[4].waiting.last_name, "Novi");
  assert.equal(teamAt(match, "home", 61)[4].waiting, null);
  const never = { ...match, substitutions: [{ ...entering, second: null }] };
  assert.equal(teamAt(never, "home", 239)[4].last_name, "Igrac4");
  assert.deepEqual(substitutionFeed(never), []);
});

test("fitnes prati mesto, taktiku i vreme ulaska", () => {
  assert.equal(fitnessAt(match, "home", lineup[1], 120), 85);
  assert.equal(Math.round(fitnessAt(match, "home", lineup[1], 240) * 100) / 100, 67.75);
  assert.equal(fitnessAt(match, "home", entering, 120), 82.5);
  assert.equal(fitnessAt(match, "away", lineup[0], 240), 91);
});

test("klupa: prvo ista pozicija, bez iskorišćenih, golman samo za golmana", () => {
  const player = (id, position, rating) => ({ id, position, rating, fitness: 100 });
  const squad = [
    player(1, "GK", 14), player(6, "GK", 12), player(7, "MF", 19), player(8, "FW", 11),
    player(9, "FW", 13), player(10, "FW", 15), player(11, "DF", 18),
  ];
  assert.deepEqual(benchFor(match, "home", squad, "FW").map((p) => p.id), [9, 8, 7, 11]);
  assert.deepEqual(benchFor(match, "home", squad, "GK").map((p) => p.id), [6]);
});
