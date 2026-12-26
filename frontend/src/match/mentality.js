export const MENTALITIES = [
  { value: "attack", label: "Napad", description: "Više šansi, ali i više prostora za protivnika" },
  { value: "control", label: "Kontrola", description: "Duži posed i mirnija igra" },
  { value: "defense", label: "Odbrana", description: "Malo šansi na obe strane, više faulova" },
];

export function mentalityLabel(value) {
  return MENTALITIES.find((item) => item.value === value)?.label ?? "";
}

export function currentMentality(match, side) {
  const changes = match.events.filter((e) => e.type === "mentality" && e.side === side);
  return changes.length ? changes[changes.length - 1].style : match[`${side}_mentality`];
}
