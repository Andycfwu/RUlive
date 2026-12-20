// Local, production-only iPhone preview. No tunnel or trust-store changes.
import { execFileSync } from "node:child_process";
import { randomBytes, X509Certificate } from "node:crypto";
import {
  existsSync,
  mkdirSync,
  readFileSync,
  writeFileSync,
  mkdtempSync,
  renameSync,
  rmSync,
} from "node:fs";
import { createServer } from "node:https";
import { networkInterfaces } from "node:os";
import { isIPv4 } from "node:net";
import { join } from "node:path";
import next from "next";

const directory = ".tls";
const rootName = "RuLive-iPhone.cer";
const port = 4443;
const address =
  process.env.LAN_IP ||
  execFileSync("ipconfig", ["getifaddr", "en0"], { encoding: "utf8" }).trim();
const host =
  execFileSync("scutil", ["--get", "LocalHostName"], {
    encoding: "utf8",
  }).trim() + ".local";
if (
  !/^[a-z0-9-]+\.local$/i.test(host) ||
  !isIPv4(address) ||
  !/^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)/.test(address) ||
  !Object.values(networkInterfaces())
    .flat()
    .some((i) => i.address === address && !i.internal)
)
  throw Error("Set LAN_IP to this Mac's private Wi-Fi IPv4 address.");
if (!existsSync(".next/BUILD_ID")) throw Error("Run npm run build first.");
process.umask(0o077);
function provision() {
  const work = mkdtempSync(".tls/setup-");
  function ssl(args, input) {
    return execFileSync("openssl", args, { cwd: work, input });
  }
  try {
    const name = "RuLive Preview " + randomBytes(4).toString("hex");
    const issuer = ssl([
      "genpkey",
      "-algorithm",
      "EC",
      "-pkeyopt",
      "ec_paramgen_curve:P-256",
    ]);
    try {
      ssl(
        [
          "req",
          "-new",
          "-x509",
          "-sha256",
          "-key",
          "/dev/stdin",
          "-days",
          "30",
          "-subj",
          "/CN=" + name,
          "-addext",
          "basicConstraints=critical,CA:TRUE,pathlen:0",
          "-addext",
          "keyUsage=critical,keyCertSign,cRLSign",
          "-addext",
          "subjectKeyIdentifier=hash",
          "-out",
          "root.pem",
        ],
        issuer,
      );
      ssl([
        "req",
        "-new",
        "-newkey",
        "ec",
        "-pkeyopt",
        "ec_paramgen_curve:P-256",
        "-nodes",
        "-keyout",
        "server.key",
        "-subj",
        "/CN=" + host,
        "-out",
        "server.csr",
      ]);
      writeFileSync(
        join(work, "extensions"),
        [
          "basicConstraints=critical,CA:FALSE",
          "keyUsage=critical,digitalSignature",
          "extendedKeyUsage=serverAuth",
          "subjectKeyIdentifier=hash",
          "authorityKeyIdentifier=keyid",
          "subjectAltName=DNS:" + host + ",IP:" + address,
        ].join("\n"),
      );
      ssl(
        [
          "x509",
          "-req",
          "-in",
          "server.csr",
          "-CA",
          "root.pem",
          "-CAkey",
          "/dev/stdin",
          "-set_serial",
          "0x" + randomBytes(16).toString("hex"),
          "-days",
          "29",
          "-sha256",
          "-extfile",
          "extensions",
          "-out",
          "server.pem",
        ],
        issuer,
      );
    } finally {
      issuer.fill(0);
    }
    ssl([
      "verify",
      "-purpose",
      "sslserver",
      "-CAfile",
      "root.pem",
      "-verify_ip",
      address,
      "server.pem",
    ]);
    ssl([
      "verify",
      "-purpose",
      "sslserver",
      "-CAfile",
      "root.pem",
      "-verify_hostname",
      host,
      "server.pem",
    ]);
    ssl(["x509", "-in", "root.pem", "-outform", "DER", "-out", rootName]);
    for (const file of ["extensions", "server.csr"]) rmSync(join(work, file));
    renameSync(work, join(directory, "preview"));
  } finally {
    rmSync(work, { recursive: true, force: true });
  }
}
mkdirSync(directory, { recursive: true, mode: 0o700 });
if (!existsSync(".tls/preview")) provision();
const read = (name) => readFileSync(join(directory, "preview", name));
const cert = read("server.pem"),
  leaf = new X509Certificate(cert),
  root = new X509Certificate(read(rootName));
if (
  !leaf.verify(root.publicKey) ||
  !leaf.checkHost(host) ||
  Date.parse(leaf.validTo) <= Date.now()
)
  throw Error(
    "Renew the local preview certificate using the README instructions.",
  );
const names = [host];
if (leaf.checkIP(address)) names.push(address);
const allowed = new Set(names.map((name) => name.toLowerCase() + ":" + port));
const app = next({ dev: false, hostname: address, port });
await app.prepare();
const handle = app.getRequestHandler();
const server = createServer(
  { key: read("server.key"), cert, minVersion: "TLSv1.2" },
  (req, res) => {
    if (
      !allowed.has(req.headers.host?.toLowerCase()) ||
      !["GET", "HEAD"].includes(req.method) ||
      !req.url.startsWith("/") ||
      req.url.startsWith("//")
    ) {
      res.writeHead(403).end();
      return;
    }
    res.setHeader("Permissions-Policy", "geolocation=(self), camera=(), microphone=()");
    res.setHeader("X-Frame-Options", "DENY");
    handle(req, res);
  },
);
server.listen(port, address, () => {
  console.log(
    "Local HTTPS preview",
    names.map((n) => "https://" + n + ":" + port).join("  "),
  );
  console.log(
    "AirDrop only .tls/preview/" + rootName,
    root.subject,
    root.fingerprint256,
  );
  console.log("Expires", leaf.validTo);
});
