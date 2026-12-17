import test from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const E = require("../docs/draft_engine.js");
const DATA = require("../docs/champions_data.js");

test("JS engine loads 173 Data Dragon champions and 55 synthetic fallback champions", () => {
  assert.equal(DATA.data_source, "RIOT_DATA_DRAGON_CACHED");
  assert.equal(DATA.champion_count, 173);
  assert.equal(DATA.synthetic_fallback.data_source, "SYNTHETIC_OFFLINE_FALLBACK");
  assert.equal(DATA.synthetic_fallback.is_synthetic, true);
  assert.equal(DATA.synthetic_fallback.champion_count, 55);
});

test("JS engine WebCrypto SHA-256 matches Python draft_manifest.json byte-for-byte", async () => {
  const manifestPath = path.resolve(__dirname, "../docs/draft_manifest.json");
  const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf-8"));
  const byId = E.indexChampions(DATA.champions);
  const crisis = E.createGame5CrisisScenario(new Set(Object.keys(byId)));
  const built = await E.buildCoachReport(crisis, byId, {
    ddragon_version: DATA.ddragon_version,
    data_source: DATA.data_source,
    gameIndex: 4,
  });
  assert.equal(built.canonical_sha256, manifest.game5_crisis_baseline.canonical_sha256);
});

test("JS Fearless Rule Engine locks picks across games while bans remain unlocked", () => {
  const byId = E.indexChampions(DATA.champions);
  const series = new E.FearlessDraftSeries({
    format_type: "BO3",
    valid_champion_ids: new Set(Object.keys(byId)),
  });
  const g1 = [
    "Sivir", "Viktor", "Nidalee", "Lulu", "Hwei", "Renata",
    "KSante", "Vi", "Sejuani", "Aatrox", "Azir", "Orianna",
    "Corki", "Lucian", "Nami", "Camille",
    "Kaisa", "Jinx", "Nautilus", "Rell",
  ];
  for (const cid of g1) series.applyAction(cid, 0);

  const locksG2 = series.getFearlessLocks(1);
  assert.equal(Boolean(locksG2.Jinx), true);
  assert.equal(Boolean(locksG2.Sivir), false);

  series.setActiveGame(1);
  series.applyAction("Sivir", 1);
  assert.throws(() => series.applyAction("Jinx", 1), /Fearless-locked/);
});

test("JS engine Game 3 retroactive swap ripples to Game 5 heatmap and locks", () => {
  const byId = E.indexChampions(DATA.champions);
  const crisis = E.createGame5CrisisScenario(new Set(Object.keys(byId)));
  assert.equal(Boolean(crisis.getFearlessLocks(4).Ashe), true);
  assert.equal(Boolean(crisis.getFearlessLocks(4).Sivir), false);

  crisis.replaceSlotAction(2, 17, "Sivir");
  const locksAfter = crisis.getFearlessLocks(4);
  assert.equal(Boolean(locksAfter.Ashe), false);
  assert.equal(Boolean(locksAfter.Sivir), true);

  const hm = E.computePoolHeatmap(crisis, 4, byId);
  assert.equal(hm.roles.ADC.top_remaining.includes("Ashe"), true);
});

test("JS engine Undo/Redo and JSON archive round-trip remain lossless", () => {
  const byId = E.indexChampions(DATA.champions);
  const valid = new Set(Object.keys(byId));
  const series = new E.FearlessDraftSeries({ format_type: "BO5", valid_champion_ids: valid });
  series.applyAction("Jinx");
  series.applyAction("Vi");
  assert.equal(series.undo(), true);
  assert.equal(series.games[0].slots[1], null);
  assert.equal(series.redo(), true);
  assert.equal(series.games[0].slots[1], "Vi");

  const exported = series.exportArchiveJson();
  const restored = E.FearlessDraftSeries.importArchive(exported, valid);
  assert.deepEqual(restored.games, series.games);
});

test("JS engine works cleanly with synthetic fallback catalog offline", () => {
  const byId = E.indexChampions(DATA.synthetic_fallback.champions);
  const crisis = E.createGame5CrisisScenario(new Set(Object.keys(byId)));
  const recs = E.recommendDraftActions(crisis, 4, byId, 5);
  assert.equal(recs.recommendations.length, 5);
  assert.equal(Object.keys(crisis.getFearlessLocks(4)).length, 40);
});
