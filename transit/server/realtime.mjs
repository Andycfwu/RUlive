import { current, refreshMs, retryMs } from "../core/realtime.ts";
// One shared request per process, only while a viewer asks. Cache failures too.
export function sharedReader(load, key) {
  let pending,
    next = 0;
  return async () => {
    if (!pending || Date.now() >= next) {
      next = Date.now() + refreshMs;
      pending = load().catch((error) => {
        next = Date.now() + retryMs;
        throw error;
      });
    }
    const result = await pending;
    return current(key, result);
  };
}
