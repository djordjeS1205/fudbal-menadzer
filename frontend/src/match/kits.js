const DARK_TEXT = "#0B1220";
const LIGHT_TEXT = "#FFFFFF";

export function textOn(color) {
  const [red, green, blue] = [1, 3, 5].map((start) => parseInt(color.slice(start, start + 2), 16));
  return red * 0.299 + green * 0.587 + blue * 0.114 > 140 ? DARK_TEXT : LIGHT_TEXT;
}

export function kitStyle(color) {
  return color ? { background: color, color: textOn(color) } : undefined;
}
