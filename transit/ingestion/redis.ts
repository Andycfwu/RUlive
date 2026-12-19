import { createClient } from "@redis/client";
import network from "../app/gtfs.json" with { type: "json" };
import type { Feeds, Snapshot, ResponseData } from "../core/contracts.ts";
import { current, fresh, maxAgeSeconds } from "../core/realtime.ts";

// Compare and replace one full feed atomically, including across worker restarts.
// Notify only after the snapshot and its absolute expiry have been installed.
const replace = `
local previous = redis.call('HGET',KEYS[1],'timestamp')
if previous and tonumber(previous) >= tonumber(ARGV[1]) then return 0 end
if tonumber(redis.call('TIME')[1]) >= tonumber(ARGV[3]) then return -1 end
redis.call('HSET',KEYS[1],'timestamp',ARGV[1],'data',ARGV[2])
redis.call('EXPIREAT',KEYS[1],ARGV[3])
redis.call('PUBLISH',KEYS[1]..':updated',ARGV[1])
return 1
`;

export function createStore(url: string, version = network.sha256) {
  const prefix = "rulive:transit:v1:" + version + ":";
  const key = (feed: keyof Feeds) => prefix + feed;
  const client = createClient({
    url,
    disableOfflineQueue: true,
    socket: { connectTimeout: 1500, reconnectStrategy: false },
    commandOptions: { timeout: 2000, rejectInFlight: true },
  });
  // Report failures in worker health without exposing connection credentials.
  client.on("error", () => {});
  let connecting: Promise<unknown> | undefined;
  async function connect() {
    if (client.isReady) return;
    connecting ??= client.connect().finally(() => {
      connecting = undefined;
    });
    await connecting;
  }

  async function write<K extends keyof Feeds>(feed: K, snapshot: Snapshot<K>) {
    const t = snapshot.timestamp;
    if (!Number.isSafeInteger(t) || !fresh(t, Date.now() / 1000))
      throw Error("Invalid snapshot timestamp");
    await connect();
    const result = await client.eval(replace, {
      keys: [key(feed)],
      arguments: [
        String(t),
        JSON.stringify(snapshot),
        String(t + maxAgeSeconds),
      ],
    });
    if (result === -1) throw Error("Expired before storage");
    return result === 1;
  }
  async function read<K extends keyof Feeds>(
    feed: K,
  ): Promise<ResponseData<K> | null> {
    await connect();
    const value = await client.hGet(key(feed), "data");
    if (value === null) return null;
    const data: Snapshot<K> = JSON.parse(value);
    if (!Number.isSafeInteger(data?.timestamp) || !Array.isArray(data[feed]))
      throw Error("Invalid shared snapshot");
    const now = Date.now() / 1000;
    return fresh(data.timestamp, now) ? current(feed, data, now) : null;
  }
  return {
    key,
    read,
    write,
    close() {
      if (client.isOpen) client.destroy();
    },
  };
}
