import { load } from "../core/vehicles.ts";
import { sharedReader } from "./realtime.mjs";
export function createReader(fetchSnapshot = load) {
  return sharedReader(fetchSnapshot, "buses");
}
