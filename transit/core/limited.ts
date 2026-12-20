// Enforce actual decoded response size even if the upstream omits Content-Length.
export async function limitedBytes(response: Response, limit: number) {
  const chunks: Uint8Array[] = [];
  let size = 0;
  if (!response.body) throw Error("Missing response body");
  const reader = response.body.getReader();
  while (true) {
    const { value: chunk, done } = await reader.read();
    if (done) break;
    size += chunk.byteLength;
    if (size > limit) {
      await reader.cancel();
      throw Error("Response exceeds size limit");
    }
    chunks.push(chunk);
  }
  return Buffer.concat(chunks, size);
}
