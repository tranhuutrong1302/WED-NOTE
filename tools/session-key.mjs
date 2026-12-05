// Pipe directly to Wrangler. This process never writes a key to disk.
import { randomBytes } from "node:crypto";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const cli = fileURLToPath(new URL("../node_modules/wrangler/bin/wrangler.js", import.meta.url));
const run = spawnSync(process.execPath, [cli, "secret", "put", "SESSION_KEY"], {
  input: randomBytes(48).toString("hex"),
  stdio: ["pipe", "inherit", "inherit"],
});
if (run.error) console.error(run.error.message);
process.exit(run.status ?? 1);
