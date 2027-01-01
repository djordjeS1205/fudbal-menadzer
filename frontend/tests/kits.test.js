import test from "node:test";
import assert from "node:assert/strict";
import { kitStyle, textOn } from "../src/match/kits.js";

test("tekst na dresu je taman na svetloj i beo na tamnoj boji", () => {
  for (const color of ["#FFFFFF", "#EAB308", "#9CA3AF", "#38BDF8", "#F97316"]) {
    assert.equal(textOn(color), "#0B1220", color);
  }
  for (const color of ["#111827", "#7F1D1D", "#1D4ED8", "#7C3AED", "#DC2626"]) {
    assert.equal(textOn(color), "#FFFFFF", color);
  }
});

test("bez boje ostaje podrazumevani izgled", () => {
  assert.equal(kitStyle(undefined), undefined);
});
