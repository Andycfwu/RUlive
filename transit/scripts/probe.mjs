import { get } from "node:http";
const port = Number(process.argv[2]);
if (![4188, 4190, 4191].includes(port)) throw Error("Unknown local service");
get(
  {
    hostname: "127.0.0.1",
    port,
    path: port === 4188 ? "/" : "/live",
    signal: AbortSignal.timeout(2500),
  },
  (res) => {
    res.resume();
    if (res.statusCode !== 200) process.exitCode = 1;
  },
).on("error", () => {
  process.exitCode = 1;
});
