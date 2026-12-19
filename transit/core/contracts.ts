// Coordinates are [longitude, latitude]. All timestamps are Unix seconds.
// Pattern indexes refer to the same static GTFS import as the client.
export type Point = [number, number];
export type Trip = { route: string; pattern: number };
export type Vehicle = Trip & {
  id: string;
  label: string | null;
  point: Point;
  time: number;
};
export type Prediction = Trip & {
  stop: string;
  trip: string;
  at: number;
  time: number;
  id: string | null;
  label: string | null;
};
export type Feeds = { buses: Vehicle; arrivals: Prediction };
export type Snapshot<K extends keyof Feeds> = { timestamp: number } & Record<
  K,
  Feeds[K][]
>;
export type ResponseData<K extends keyof Feeds> = Snapshot<K> & { now: number };
