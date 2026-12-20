// The longest benchmark collects 181,500 latencies. Spreading that many
// arguments into Math.max exceeds the engine's call stack on some hosts.
export function maximum(values) {
  return values.reduce((peak, value) => Math.max(peak, value), 0);
}
