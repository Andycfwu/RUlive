import { load } from "../core/arrivals.ts";
import { sharedReader } from "./realtime.mjs";
export function createReader(fetchSnapshot = load) {
  return sharedReader(fetchSnapshot, "arrivals");
}
