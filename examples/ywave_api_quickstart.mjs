#!/usr/bin/env node
import { parseArgs } from "node:util";

const BASES = new Map([
  ["cn", "https://yw.ljvideo.cn/api/open/v1"],
  ["global", "https://studio.imzyw.com/api/open/v1"]
]);

// All rates stored as exact integer micro-yuan (1,000,000 = CNY 1.00 = 1.00 Credit). Verified 2026-12-26.
const CATALOG = {
  "seedance-2.6": {
    minD: 4, maxD: 30, res: ["480P", "720P"],
    officialRates: { "480P": 1150000, "720P": 1510000 }, officialName: "Volcengine / fal.ai / BytePlus ref",
    routes: [
      { name: "Flash Per-Second", id: "model-392400771926196214", mode: "sec", minD: 4, maxD: 30, rates: { "480P": 100000, "720P": 120000 } },
      { name: "Flash Per-Run", id: "model-392334768842175204", mode: "run", minD: 4, maxD: 30, rates: { "480P": 1900000, "720P": 3000000 } },
      { name: "Flagship Per-Second", id: "model-392314331259042377", mode: "sec", minD: 10, maxD: 30, rates: { "720P": 330000 } },
      { name: "Full Saver Per-Run", id: "model-1797839494588339", mode: "run", minD: 5, maxD: 30, rates: { "720P": 5000000 } },
      { name: "Standard Per-Run (no ref)", id: "model-392326527665961837", mode: "run", minD: 10, maxD: 30, rates: { "720P": 8200000 } }
    ]
  },
  "muse-video-2": {
    minD: 4, maxD: 30, res: ["720P"],
    officialRates: { "720P": 576000 }, officialName: "Meta Muse Video 2 Official ref ($2.40/30s)",
    routes: [
      { name: "Meta Muse Video 2 (Native Audio)", id: "model-394873088030400010", mode: "run", minD: 4, maxD: 30, rates: { "720P": 1900000 } }
    ]
  },
  "happywan": {
    minD: 5, maxD: 45, res: ["480P", "720P", "1080P"],
    officialRates: { "480P": 300000, "720P": 600000, "1080P": 1200000 }, officialName: "Alibaba Cloud Bailian ref",
    routes: [
      { name: "Special Per-Second", id: "model-388373234946412546", mode: "sec", minD: 10, maxD: 45, rates: { "480P": 120000, "720P": 180000, "1080P": 300000 } },
      { name: "High-Quota Per-Second", id: "model-179675078077178843", mode: "sec", minD: 5, maxD: 45, rates: { "480P": 138000, "720P": 299000, "1080P": 552000 } },
      { name: "Per-Run (no ref)", id: "model-391156574416556714", mode: "run", minD: 5, maxD: 45, rates: { "480P": 4025000, "720P": 7475000 } }
    ]
  },
  "pixverse-v7": {
    minD: 10, maxD: 60, res: ["480P", "720P", "1080P"],
    officialRates: { "1080P": 900000 }, officialName: "Official 1080P ref",
    routes: [
      { name: "Special Per-Second", id: "model-1797423901545409", mode: "sec", minD: 10, maxD: 60, rates: { "480P": 115000, "720P": 207000, "1080P": 345000 } }
    ]
  },
  "kling-4.5": {
    minD: 10, maxD: 45, res: ["480P", "1080P"],
    routes: [
      { name: "Kling 4.5 Per-Second", id: "model-390902319505469232", mode: "sec", minD: 10, maxD: 45, rates: { "480P": 184000, "1080P": 632500 } }
    ]
  },
  "seedance-2.5": {
    minD: 4, maxD: 30, res: ["480P", "720P"],
    routes: [
      { name: "Seedance 2.5 Per-Second", id: "model-380066518676792496", mode: "sec", minD: 4, maxD: 30, rates: { "480P": 237900, "720P": 328900 } }
    ]
  }
};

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
      model: { type: "string", default: "seedance-2.6" },
      duration: { type: "string", default: "30" },
      resolution: { type: "string", default: "720P" },
      attempts: { type: "string", default: "3" },
      clips: { type: "string", default: "20" },
      region: { type: "string", default: "global" },
      "read-path": { type: "string" },
      help: { type: "boolean", short: "h" }
    }
  });
  if (values.help) {
    console.log("Usage: node ywave_api_quickstart.mjs [--model seedance-2.6|muse-video-2|happywan|pixverse-v7|kling-4.5|seedance-2.5]\n" +
      "  [--duration 4–60] [--resolution 480P|720P|1080P] [--attempts 1–10] [--clips 1–500]\n" +
      "  [--region global|cn] [--read-path DOCUMENTED_GET_PATH]");
    return;
  }
  const spec = Object.hasOwn(CATALOG, values.model) ? CATALOG[values.model] : null;
  if (!spec) throw new Error("--model must be one of: " + Object.keys(CATALOG).join(", "));
  const duration = integer(values.duration, spec.minD, spec.maxD, "--duration");
  const attempts = integer(values.attempts, 1, 10, "--attempts");
  const clips = integer(values.clips, 1, 500, "--clips");
  if (!spec.res.includes(values.resolution)) {
    throw new Error("--resolution for " + values.model + " must be one of: " + spec.res.join(", "));
  }
  const base = BASES.get(values.region);
  if (!base) throw new Error("--region must be global or cn");
  const path = values["read-path"];
  const key = process.env.YWAVE_API_KEY?.trim();
  if (path !== undefined) {
    if (!/^\/[\w~-]+(?:\/[\w~-]+)*\/?(?:\?[!-~]*)?$/.test(path) || /[#\s]/.test(path)) {
      throw new Error("Use a documented relative GET path such as /models, without a fragment");
    }
    if (!key) throw new Error("Set YWAVE_API_KEY before using --read-path");
  }

  const eligible = spec.routes
    .filter(r => Object.hasOwn(r.rates, values.resolution) && duration >= r.minD && duration <= r.maxD)
    .map(r => ({
      ...r,
      unit: r.mode === "sec" ? r.rates[values.resolution] * duration : r.rates[values.resolution]
    }))
    .sort((a, b) => a.unit - b.unit);
  const best = eligible[0];
  const perClip = best.unit * attempts;
  const monthly = perClip * clips;

  console.log("Best YWave route (" + values.model + ", " + duration + "s, " + values.resolution + "): " +
    best.name + " [" + best.id + "]");
  console.log("Estimate: CNY " + (best.unit / 1e6).toFixed(2) + "/run | CNY " +
    (perClip / 1e6).toFixed(2) + "/finished clip | CNY " + (monthly / 1e6).toFixed(2) + "/month");

  if (spec.officialRates && Object.hasOwn(spec.officialRates, values.resolution)) {
    const offUnit = spec.officialRates[values.resolution] * duration;
    console.log(spec.officialName + ": CNY " + (offUnit / 1e6).toFixed(2) + "/run (save " +
      ((1 - best.unit / offUnit) * 100).toFixed(1) + "%)");
  }

  if (path === undefined) return;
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
