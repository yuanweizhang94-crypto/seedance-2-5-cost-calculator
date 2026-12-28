#!/usr/bin/env node
import { parseArgs } from "node:util";

const API_BASE = "https://studio.imzyw.com/api/open/v1";
const PUBLIC_MODELS_URL = "https://studio.imzyw.com/api/public/models";
const STUDIO_USD_PER_CREDIT = 89 / 480; // Studio Volume Pack: $89 -> 480 credits (~$0.1854/cr)

// Exact integer micro-credits (1,000,000 = 1.00 Credit). Synced 2026-12-28 from https://studio.imzyw.com/api/public/models
const CATALOG = {
  "seedance-2.6": {
    minD: 4, maxD: 30, res: ["480P", "720P"],
    benchUsdMicro: { "480P": 140000, "720P": 200000 }, benchName: "Western Seedance API avg",
    routes: [
      { name: "Flash (Per-Sec)", id: "model-392400771926196214", mode: "sec", minD: 4, maxD: 30, rates: { "480P": 200000, "720P": 240000 } },
      { name: "Flash (Flat Rate)", id: "model-392334768842175204", mode: "run", minD: 4, maxD: 30, rates: { "480P": 3800000, "720P": 6000000 } },
      { name: "Pro (Per-Sec)", id: "model-392314331259042377", mode: "sec", minD: 10, maxD: 30, rates: { "720P": 660000 } },
      { name: "Pro Saver (Flat)", id: "model-1797839494588339", mode: "run", minD: 5, maxD: 30, rates: { "720P": 10000000 } },
      { name: "Standard (Flat)", id: "model-392326527665961837", mode: "run", minD: 10, maxD: 30, rates: { "720P": 16400000 } }
    ]
  },
  "happywan": {
    minD: 2, maxD: 45, res: ["480P", "720P", "1080P"],
    benchUsdMicro: { "480P": 80000, "720P": 120000, "1080P": 200000 }, benchName: "Overseas Cloud ref",
    routes: [
      { name: "HappyWan Promo (Flat)", id: "model-395663641099104262", mode: "run", minD: 2, maxD: 45, rates: { "480P": 2300000, "720P": 4600000 } },
      { name: "HappyWan (Per-Sec)", id: "model-388373234946412546", mode: "sec", minD: 10, maxD: 45, rates: { "480P": 216000, "720P": 324000, "1080P": 540000 } },
      { name: "HappyWan High-Quota (Per-Sec)", id: "model-179675078077178843", mode: "sec", minD: 5, maxD: 45, rates: { "480P": 193200, "720P": 418600, "1080P": 772800 } },
      { name: "HappyWan Flat (Image/Text)", id: "model-391156574416556714", mode: "run", minD: 5, maxD: 45, rates: { "480P": 8050000, "720P": 14950000 } }
    ]
  },
  "pixverse-v7": {
    minD: 10, maxD: 60, res: ["480P", "720P", "1080P"],
    benchUsdMicro: { "1080P": 142000 }, benchName: "PixVerse official 1080P ref",
    routes: [
      { name: "PixVerse V7", id: "model-1797423901545409", mode: "sec", minD: 10, maxD: 60, rates: { "480P": 155300, "720P": 279500, "1080P": 465800 } }
    ]
  },
  "kling-4.5": {
    minD: 4, maxD: 45, res: ["480P", "1080P"],
    routes: [
      { name: "Kling 4.5 (Per-Sec)", id: "model-390902319505469232", mode: "sec", minD: 4, maxD: 45, rates: { "480P": 232000, "1080P": 681500 } }
    ]
  },
  "seedance-2.5": {
    minD: 10, maxD: 30, res: ["480P", "720P", "1080P"],
    benchUsdMicro: { "480P": 140000, "720P": 200000 }, benchName: "Western Seedance API avg",
    routes: [
      { name: "Seedance 2.5 (Per-Sec)", id: "model-102195989758083702", mode: "sec", minD: 10, maxD: 30, rates: { "480P": 420000, "720P": 700000, "1080P": 2160000 } }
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
      "check-health": { type: "boolean", default: false },
      "read-path": { type: "string" },
      help: { type: "boolean", short: "h" }
    }
  });
  if (values.help) {
    console.log("Usage: node ywave_api_quickstart.mjs [--model seedance-2.6|happywan|pixverse-v7|kling-4.5|seedance-2.5]\n" +
      "  [--duration 2–60] [--resolution 480P|720P|1080P] [--attempts 1–10] [--clips 1–500]\n" +
      "  [--check-health] [--read-path DOCUMENTED_GET_PATH]");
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
      unitCr: r.mode === "sec" ? r.rates[values.resolution] * duration : r.rates[values.resolution]
    }))
    .sort((a, b) => a.unitCr - b.unitCr);
  const best = eligible[0];
  const clipCr = best.unitCr * attempts;
  const monthlyCr = clipCr * clips;
  const unitUsd = (best.unitCr / 1e6) * STUDIO_USD_PER_CREDIT;
  const monthlyUsd = (monthlyCr / 1e6) * STUDIO_USD_PER_CREDIT;

  const fmtCr2 = micro => (Math.floor((micro + 5000) / 10000) / 100).toFixed(2);
  console.log("Best YWave route (" + values.model + ", " + duration + "s, " + values.resolution + "): " +
    best.name + " [" + best.id + "]");
  console.log("Estimate: " + fmtCr2(best.unitCr) + " cr/run (~$" + unitUsd.toFixed(2) + ") | " +
    fmtCr2(clipCr) + " cr/clip | " + fmtCr2(monthlyCr) + " cr/month (~$" + monthlyUsd.toFixed(2) + " @ Studio Pack)");

  if (spec.benchUsdMicro && Object.hasOwn(spec.benchUsdMicro, values.resolution)) {
    const benchUsd = (spec.benchUsdMicro[values.resolution] * duration) / 1e6;
    console.log(spec.benchName + ": $" + benchUsd.toFixed(2) + "/run (save " +
      ((1 - unitUsd / benchUsd) * 100).toFixed(1) + "%)");
  }

  if (values["check-health"]) {
    try {
      const hRes = await fetch(PUBLIC_MODELS_URL, { headers: { Accept: "application/json" }, signal: AbortSignal.timeout(15000) });
      const data = await hRes.json();
      const match = (data.data || []).find(m => m.code === best.id);
      if (match) {
        console.log(`Live health [${best.id}]: ${match.statusNote?.en ?? match.status} | 12h success=${match.health?.successRate}% | avg=${match.health?.avgDurationSec}s`);
      }
    } catch (err) {
      console.error("Health check skipped:", err.message);
    }
  }

  if (path === undefined) return;
  let response;
  try {
    response = await fetch(API_BASE + path, {
      headers: { "X-API-Key": key },
      redirect: "manual",
      signal: AbortSignal.timeout(15000)
    });
  } catch {
    throw new Error("GET failed. Check the network and key format.");
  }
  await response.body?.cancel();
  if (!response.ok) throw new Error("GET HTTP " + response.status);
  console.log("GET HTTP " + response.status);
}

main().catch(error => {
  console.error(error.message);
  process.exitCode = 1;
});
