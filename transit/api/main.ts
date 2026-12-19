import { createApi } from "./server.ts";

const api = await createApi(
  process.env.TRANSIT_REDIS_URL || "redis://127.0.0.1:6391",
);
process.once("SIGINT", api.close);
process.once("SIGTERM", api.close);
api.server.once("error", (error) => {
  api.close();
  console.error(error.message);
  process.exitCode = 1;
});
api.server.listen(4191, "127.0.0.1", () =>
  console.log("Transit API http://127.0.0.1:4191/v1/snapshot"),
);
