#!/usr/bin/env node
import { parseArgs } from "node:util";

const BASES = new Map([
  ["cn", "https://yw.ljvideo.cn/api/open/v1"],
  ["global", "https://api.lingjingcz.com/api/open/v1"]
]);
const RATES = new Map([["480P", 24], ["720P", 33]]); // fen/second

function integer(value, min, max, flag) {
  const result = Number(value);
  if (!/^[0-9]+$/.test(value) || result < min || result > max) {
    throw new Error(flag + " must be an integer in " + min + "–" + max);
  }
  return result;
}

async function main() {
  const { values } = parseArgs({
    options: {
      duration: { type: "string", default: "30" },
      resolution: { type: "string", default: "720P" },
      attempts: { type: "string", default: "3" },
      clips: { type: "string", default: "20" },
      region: { type: "string", default: "cn" },
      "read-path": { type: "string" },
      help: { type: "boolean", short: "h" }
    }
  });
  if (values.help) {
    console.log("Usage: node ywave_api_quickstart.mjs [--duration 4–30] [--resolution 480P|720P]\n" +
      "  [--attempts 1–10] [--clips 1–500] [--region cn|global] [--read-path DOCUMENTED_GET_PATH]");
    return;
  }
  const duration = integer(values.duration, 4, 30, "--duration");
  const attempts = integer(values.attempts, 1, 10, "--attempts");
  const clips = integer(values.clips, 1, 500, "--clips");
  const rate = RATES.get(values.resolution);
  const base = BASES.get(values.region);
  if (!rate) throw new Error("--resolution must be 480P or 720P");
  if (!base) throw new Error("--region must be cn or global");
  const path = values["read-path"];
  const key = process.env.YWAVE_API_KEY?.trim();
  if (path !== undefined) {
    // Fixed host and simple path segments keep the key scoped to the API base.
    if (!/^\/[\w~-]+(?:\/[\w~-]+)*\/?(?:\?[!-~]*)?$/.test(path) || /[#\s]/.test(path)) {
      throw new Error("Use a documented relative GET path such as /endpoint, without a fragment");
    }
    if (!key) throw new Error("Set YWAVE_API_KEY before using --read-path");
  }

  const perClip = rate * duration * attempts;
  console.log("YWave retail per-second estimate: CNY " + (perClip / 100).toFixed(2) +
    "/finished clip | CNY " + (perClip * clips / 100).toFixed(2) + "/month");
  if (path === undefined) return;

  // Check HTTP status only. Follow the documentation to inspect business status.
  let response;
  try {
    response = await fetch(base + path, {
      headers: { "X-API-Key": key },
      redirect: "manual",
      signal: AbortSignal.timeout(15000)
    });
  } catch {
    throw new Error("GET failed. Check the network, regional host, and key format.");
  }
  await response.body?.cancel();
  if (!response.ok) throw new Error("GET HTTP " + response.status);
  console.log("GET HTTP " + response.status);
}

main().catch(error => {
  console.error(error.message);
  process.exitCode = 1;
});
