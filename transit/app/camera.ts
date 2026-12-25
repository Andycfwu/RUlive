// MapLibre bearings are degrees clockwise from north. Keep the curb side
// visible by aiming a little to the left of the direction of travel.
export function viewingAngle(heading: number) {
  return (heading * 180) / Math.PI - 58;
}

export function turnDelta(from: number, to: number) {
  return ((((to - from + 180) % 360) + 360) % 360) - 180;
}

// Exponential response independent of screen refresh rate, with a hard slew
// limit. Cap the first frame after a gap so a new GPS fix can't spin the map.
export function easeHeading(from: number, to: number, elapsedMs: number) {
  const delta = turnDelta(from, to);
  if (Math.abs(delta) < 0.12) return from + delta;
  const dt = Math.max(0, Math.min(64, elapsedMs));
  const limit = 0.06 * dt;
  return (
    from + Math.max(-limit, Math.min(limit, delta * (1 - Math.exp(-dt / 300))))
  );
}

export function viewingZoom(width: number, height: number, landmarks = false) {
  // On the Plaza approach a bus-only close-up cuts off almost the entire
  // facade. Frame about one block on entry, then respect the rider's pinch.
  const zoom =
    (landmarks ? 18.72 : 19.65) + Math.log2(Math.min(width, height) / 390);
  return Math.min(
    landmarks ? 19.25 : 20,
    Math.max(landmarks ? 18.32 : 18.7, zoom),
  );
}
