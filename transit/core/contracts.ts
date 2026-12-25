// Coordinates are [longitude, latitude]. All timestamps are Unix seconds.
// Pattern indexes refer to the same static GTFS import as the client.
export type Point = [number, number];
export type Trip = { route: string; pattern: number };
export type Vehicle = Trip & {
  id: string;
  label: string | null;
  identity?: "paired" | "conflict";
  point: Point;
  time: number;
};
type Occurrence = Trip & {
  trip: string;
  time: number;
  serviceDate?: string;
  sequence?: number;
};
export type Disruption = Occurrence &
  ({ kind: "canceled" } | { kind: "skipped"; stop: string });
export type Prediction = Occurrence & {
  stop: string;
  at: number;
  id: string | null;
  label: string | null;
};
export type Feeds = { buses: Vehicle; arrivals: Prediction };
export type Snapshot<K extends keyof Feeds> = {
  timestamp: number;
  notices?: Disruption[];
} & Record<K, Feeds[K][]>;
export type ResponseData<K extends keyof Feeds> = Snapshot<K> & { now: number };
