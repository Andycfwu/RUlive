import type { Prediction, Vehicle } from "../core/contracts.ts";

// Candidate exteriors from dated fleet photos and roster ranges. A matching
// tracker confirms a reported number, never a VIN, propulsion, or current wrap.
export const models = {
  generic: "Unidentified bus",
  axess: "ENC Axess BRT",
  "axess-23": "ENC Axess BRT",
  xd40: "New Flyer XD40",
  "xd40-silver": "New Flyer XD40",
  "xd40-panel": "New Flyer XD40",
  "xd40-stripes": "New Flyer XD40",
  electric: "Gillig electric",
  diesel: "Gillig Low Floor diesel",
  shuttle: "ENC E-Z Rider II",
  "shuttle-blue": "ENC E-Z Rider II",
};
export type Variant = keyof typeof models;
export type Appearance = {
  variant: Variant;
  number: string;
  evidence: "paired" | "roster" | "unidentified" | "conflict";
};

function candidate(label: string): Variant {
  // The published electric group includes suffix-free feed labels. Leave
  // their on-bus digits untouched. Do not normalize any other suffix.
  if (/^405[4-8]E?$/.test(label)) return "electric";
  if (!/^[1-9]\d{3,4}$/.test(label)) return "generic";
  const n = Number(label);
  if (n === 2501) return "xd40-silver";
  if (n === 2503) return "xd40-panel";
  if (n === 2309) return "xd40-stripes";
  if ((n >= 2305 && n <= 2312) || (n >= 2502 && n <= 2510)) return "xd40";
  if (n >= 2685 && n <= 2699) return "axess-23";
  if (n >= 2741 && n <= 2765) return "axess";
  if (n === 2952) return "shuttle-blue";
  if (n === 2951 || (n >= 2954 && n <= 2957)) return "shuttle";
  if (n >= 12491 && n <= 12500) return "diesel";
  return "generic";
}

// Check all visible feeds before filtering down to the chosen route. Conflicts
// suppress the paint, not the GPS fix. No rider-side history or extra requests.
export function fleetAppearance(
  buses: readonly Pick<Vehicle, "id" | "label" | "identity">[],
  arrivals: readonly Prediction[] = [],
  selected?: Vehicle | Prediction,
) {
  const byId = new Map<string, string>();
  const byLabel = new Map<string, string>();
  const conflicts = new Set<string>();
  for (const { id, label } of [...buses, ...arrivals]) {
    if (!id || !label) continue;
    const other = byLabel.get(label);
    if (other && other !== id) {
      conflicts.add(id);
      conflicts.add(other);
    }
    if (byId.has(id) && byId.get(id) !== label) conflicts.add(id);
    byLabel.set(label, id);
    byId.set(id, label);
  }
  if (
    selected?.id &&
    selected.label &&
    byId.has(selected.id) &&
    selected.label !== byId.get(selected.id)
  )
    conflicts.add(selected.id);
  const result = new Map<string, Appearance>();
  for (const { id, label, identity } of buses) {
    const conflict = identity === "conflict" || conflicts.has(id);
    const variant = id && label && !conflict ? candidate(label) : "generic";
    result.set(id, {
      variant,
      number: variant === "generic" ? "" : label!,
      evidence: conflict
        ? "conflict"
        : variant === "generic"
          ? "unidentified"
          : (identity ?? "roster"),
    });
  }
  return result;
}
