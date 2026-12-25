import { createHash } from "node:crypto";
import type { Snapshot } from "../core/contracts.ts";

// Optional, operator-reviewed references only. No collection or storage of
// newly seen trackers. Private references never enter the static web bundle.
export function identityGuard(input = "") {
  const byLabel = new Map<string, string>();
  const byTracker = new Map<string, string>();
  if (input)
    for (const pair of input.split(",")) {
      const parts = /^(\d{4,5}E?):([a-f0-9]{64})$/.exec(pair);
      if (!parts || byLabel.has(parts[1]) || byTracker.has(parts[2]))
        throw Error("Invalid or conflicting fleet references");
      byLabel.set(parts[1], parts[2]);
      byTracker.set(parts[2], parts[1]);
    }
  return (snapshot: Snapshot<"buses">) => {
    if (!byTracker.size) return snapshot;
    for (const bus of snapshot.buses) {
      if (!bus.label || bus.identity === "conflict") continue;
      const digest = createHash("sha256").update(bus.id).digest("hex");
      if (byTracker.get(digest) === bus.label) bus.identity = "paired";
      else if (byTracker.has(digest) || byLabel.has(bus.label))
        bus.identity = "conflict";
    }
    return snapshot;
  };
}
