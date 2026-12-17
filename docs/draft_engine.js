/* DraftPilot Pure JS Engine — Fearless Draft Rules, Heatmap, Planner & WebCrypto SHA-256
 * Works identically in Browser (<script>) and Node.js (require). Zero external CDN/npm deps.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.DraftPilotEngine = factory();
  }
}(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  const ROLES = ["TOP", "JUNGLE", "MID", "ADC", "SUPPORT"];
  const ARCHIVE_SCHEMA = "draftpilot.series.v1";
  const TIER_WEIGHT = { S: 40.0, A: 28.0, B: 16.0, C: 8.0 };

  const DRAFT_SEQUENCE = [
    { index: 0, code: "BB1", side: "BLUE", action: "BAN", phase: 1 },
    { index: 1, code: "RB1", side: "RED", action: "BAN", phase: 1 },
    { index: 2, code: "BB2", side: "BLUE", action: "BAN", phase: 1 },
    { index: 3, code: "RB2", side: "RED", action: "BAN", phase: 1 },
    { index: 4, code: "BB3", side: "BLUE", action: "BAN", phase: 1 },
    { index: 5, code: "RB3", side: "RED", action: "BAN", phase: 1 },
    { index: 6, code: "BP1", side: "BLUE", action: "PICK", phase: 1 },
    { index: 7, code: "RP1", side: "RED", action: "PICK", phase: 1 },
    { index: 8, code: "RP2", side: "RED", action: "PICK", phase: 1 },
    { index: 9, code: "BP2", side: "BLUE", action: "PICK", phase: 1 },
    { index: 10, code: "BP3", side: "BLUE", action: "PICK", phase: 1 },
    { index: 11, code: "RP3", side: "RED", action: "PICK", phase: 1 },
    { index: 12, code: "RB4", side: "RED", action: "BAN", phase: 2 },
    { index: 13, code: "BB4", side: "BLUE", action: "BAN", phase: 2 },
    { index: 14, code: "RB5", side: "RED", action: "BAN", phase: 2 },
    { index: 15, code: "BB5", side: "BLUE", action: "BAN", phase: 2 },
    { index: 16, code: "RP4", side: "RED", action: "PICK", phase: 2 },
    { index: 17, code: "BP4", side: "BLUE", action: "PICK", phase: 2 },
    { index: 18, code: "BP5", side: "BLUE", action: "PICK", phase: 2 },
    { index: 19, code: "RP5", side: "RED", action: "PICK", phase: 2 },
  ];

  function deepClone(obj) {
    return JSON.parse(JSON.stringify(obj));
  }

  function canonicalize(value) {
    if (Array.isArray(value)) {
      return value.map(canonicalize);
    }
    if (value !== null && typeof value === "object") {
      const sorted = {};
      for (const key of Object.keys(value).sort()) {
        sorted[key] = canonicalize(value[key]);
      }
      return sorted;
    }
    return value;
  }

  function canonicalJson(obj) {
    return JSON.stringify(canonicalize(obj));
  }

  async function webCryptoSha256Hex(objOrString) {
    const text = typeof objOrString === "string" ? objOrString : canonicalJson(objOrString);
    const bytes = new TextEncoder().encode(text);
    const subtle =
      (typeof globalThis !== "undefined" && globalThis.crypto && globalThis.crypto.subtle) ||
      null;
    if (!subtle) {
      throw new Error("WebCrypto subtle API is unavailable in this environment.");
    }
    const digestBuf = await subtle.digest("SHA-256", bytes);
    return Array.from(new Uint8Array(digestBuf))
      .map((b) => b.toString(16).padStart(2, "0"))
      .join("");
  }

  function indexChampions(championsList) {
    const byId = {};
    for (const c of championsList || []) {
      byId[c.id] = c;
    }
    return byId;
  }

  class FearlessDraftSeries {
    constructor(opts) {
      const o = opts || {};
      const fmt = String(o.format_type || "BO5").toUpperCase();
      if (fmt !== "BO3" && fmt !== "BO5") {
        throw new Error("Unsupported series format: " + fmt);
      }
      this.format_type = fmt;
      this.max_games = fmt === "BO3" ? 3 : 5;
      this.blue_team = String(o.blue_team || "Cloud9");
      this.red_team = String(o.red_team || "TL Honda");
      this.valid_champion_ids = o.valid_champion_ids ? new Set(o.valid_champion_ids) : null;
      this.active_game_index = 0;
      this.games = Array.from({ length: this.max_games }, (_, i) => ({
        game_number: i + 1,
        slots: Array(DRAFT_SEQUENCE.length).fill(null),
      }));
      this.coach_notes = "";
      this._undo_stack = [];
      this._redo_stack = [];
    }

    _snapshotState() {
      return {
        format_type: this.format_type,
        blue_team: this.blue_team,
        red_team: this.red_team,
        active_game_index: this.active_game_index,
        games: deepClone(this.games),
        coach_notes: this.coach_notes,
      };
    }

    _restoreState(st) {
      this.format_type = String(st.format_type);
      this.max_games = this.format_type === "BO3" ? 3 : 5;
      this.blue_team = String(st.blue_team);
      this.red_team = String(st.red_team);
      this.active_game_index = Number(st.active_game_index || 0);
      this.games = deepClone(st.games);
      this.coach_notes = String(st.coach_notes || "");
    }

    _pushUndo() {
      this._undo_stack.push(this._snapshotState());
      this._redo_stack = [];
    }

    setActiveGame(gameIndex) {
      if (gameIndex < 0 || gameIndex >= this.max_games) {
        throw new Error("Game index out of range: " + gameIndex);
      }
      this.active_game_index = gameIndex;
    }

    getFearlessLocks(gameIndex) {
      if (gameIndex < 0 || gameIndex >= this.max_games) {
        throw new Error("Game index out of range: " + gameIndex);
      }
      const locks = {};
      for (let gi = 0; gi < gameIndex; gi++) {
        const game = this.games[gi];
        for (const slotMeta of DRAFT_SEQUENCE) {
          if (slotMeta.action !== "PICK") continue;
          const cid = game.slots[slotMeta.index];
          if (cid) {
            locks[cid] = {
              champion_id: cid,
              locked_in_game: gi + 1,
              side: slotMeta.side,
              slot_code: slotMeta.code,
            };
          }
        }
      }
      return locks;
    }

    getGameBans(gameIndex) {
      const game = this.games[gameIndex];
      const out = { BLUE: [], RED: [] };
      for (const s of DRAFT_SEQUENCE) {
        if (s.action !== "BAN") continue;
        const cid = game.slots[s.index];
        if (cid) out[s.side].push(cid);
      }
      return out;
    }

    getGamePicks(gameIndex) {
      const game = this.games[gameIndex];
      const out = { BLUE: [], RED: [] };
      for (const s of DRAFT_SEQUENCE) {
        if (s.action !== "PICK") continue;
        const cid = game.slots[s.index];
        if (cid) out[s.side].push(cid);
      }
      return out;
    }

    getCurrentSlot(gameIndex) {
      const gi = gameIndex === undefined || gameIndex === null ? this.active_game_index : gameIndex;
      const slots = this.games[gi].slots;
      for (const s of DRAFT_SEQUENCE) {
        if (slots[s.index] === null) return { ...s };
      }
      return null;
    }

    getUnavailableInGame(gameIndex) {
      const set = new Set(Object.keys(this.getFearlessLocks(gameIndex)));
      for (const cid of this.games[gameIndex].slots) {
        if (cid) set.add(cid);
      }
      return set;
    }

    applyAction(championId, gameIndex) {
      const gi = gameIndex === undefined || gameIndex === null ? this.active_game_index : gameIndex;
      if (this.valid_champion_ids && !this.valid_champion_ids.has(championId)) {
        throw new Error("Unknown champion id: " + championId);
      }
      const slot = this.getCurrentSlot(gi);
      if (!slot) {
        throw new Error("Game " + (gi + 1) + " draft is already complete (20/20 slots).");
      }
      const locks = this.getFearlessLocks(gi);
      if (locks[championId]) {
        const info = locks[championId];
        throw new Error(
          championId + " is Fearless-locked from Game " + info.locked_in_game + " (" + info.slot_code + ")."
        );
      }
      if (this.games[gi].slots.includes(championId)) {
        throw new Error(championId + " is already drafted or banned in Game " + (gi + 1) + ".");
      }
      this._pushUndo();
      this.games[gi].slots[slot.index] = championId;
      return { game_number: gi + 1, slot, champion_id: championId };
    }

    replaceSlotAction(gameIndex, slotIndex, newChampionId) {
      if (gameIndex < 0 || gameIndex >= this.max_games) {
        throw new Error("Game index out of range: " + gameIndex);
      }
      if (slotIndex < 0 || slotIndex >= DRAFT_SEQUENCE.length) {
        throw new Error("Slot index out of range: " + slotIndex);
      }
      if (this.valid_champion_ids && !this.valid_champion_ids.has(newChampionId)) {
        throw new Error("Unknown champion id: " + newChampionId);
      }
      const locksBefore = this.getFearlessLocks(gameIndex);
      if (locksBefore[newChampionId]) {
        const info = locksBefore[newChampionId];
        throw new Error(
          "Cannot set " + newChampionId + " in Game " + (gameIndex + 1) + ": locked in Game " + info.locked_in_game + "."
        );
      }
      const gameSlots = this.games[gameIndex].slots;
      for (let idx = 0; idx < gameSlots.length; idx++) {
        if (idx !== slotIndex && gameSlots[idx] === newChampionId) {
          throw new Error(newChampionId + " is already present in Game " + (gameIndex + 1) + ".");
        }
      }
      const slotMeta = DRAFT_SEQUENCE[slotIndex];
      if (slotMeta.action === "PICK") {
        for (let later = gameIndex + 1; later < this.max_games; later++) {
          if (this.games[later].slots.includes(newChampionId)) {
            throw new Error(
              "Cannot lock " + newChampionId + " in Game " + (gameIndex + 1) + ": already used in Game " + (later + 1) + "."
            );
          }
        }
      }
      const oldChampionId = gameSlots[slotIndex];
      this._pushUndo();
      gameSlots[slotIndex] = newChampionId;
      return {
        game_number: gameIndex + 1,
        slot_code: slotMeta.code,
        old_champion_id: oldChampionId,
        new_champion_id: newChampionId,
      };
    }

    clearLastSlot(gameIndex) {
      const gi = gameIndex === undefined || gameIndex === null ? this.active_game_index : gameIndex;
      const slots = this.games[gi].slots;
      for (let i = slots.length - 1; i >= 0; i--) {
        if (slots[i] !== null) {
          this._pushUndo();
          const removed = slots[i];
          slots[i] = null;
          return removed;
        }
      }
      return null;
    }

    canUndo() {
      return this._undo_stack.length > 0;
    }

    canRedo() {
      return this._redo_stack.length > 0;
    }

    undo() {
      if (!this._undo_stack.length) return false;
      this._redo_stack.push(this._snapshotState());
      const prev = this._undo_stack.pop();
      this._restoreState(prev);
      return true;
    }

    redo() {
      if (!this._redo_stack.length) return false;
      this._undo_stack.push(this._snapshotState());
      const nxt = this._redo_stack.pop();
      this._restoreState(nxt);
      return true;
    }

    exportArchive() {
      return {
        schema: ARCHIVE_SCHEMA,
        exported_at_utc: new Date().toISOString().replace(/\.\d{3}Z$/, "Z"),
        format_type: this.format_type,
        blue_team: this.blue_team,
        red_team: this.red_team,
        active_game_index: this.active_game_index,
        coach_notes: this.coach_notes,
        games: deepClone(this.games),
      };
    }

    exportArchiveJson() {
      return JSON.stringify(this.exportArchive(), null, 2);
    }

    static importArchive(raw, validChampionIds) {
      const data = typeof raw === "string" ? JSON.parse(raw) : deepClone(raw);
      if (!data || data.schema !== ARCHIVE_SCHEMA) {
        throw new Error("Unsupported archive schema: " + (data && data.schema));
      }
      const series = new FearlessDraftSeries({
        format_type: data.format_type,
        blue_team: data.blue_team || "Blue",
        red_team: data.red_team || "Red",
        valid_champion_ids: validChampionIds,
      });
      const gamesRaw = data.games || [];
      if (gamesRaw.length !== series.max_games) {
        throw new Error("Expected " + series.max_games + " games, got " + gamesRaw.length);
      }
      series.coach_notes = String(data.coach_notes || "");
      series.active_game_index = Number(data.active_game_index || 0);
      for (let gi = 0; gi < gamesRaw.length; gi++) {
        const slots = gamesRaw[gi].slots || [];
        if (slots.length !== DRAFT_SEQUENCE.length) {
          throw new Error("Game " + (gi + 1) + " must have " + DRAFT_SEQUENCE.length + " slots");
        }
        const locks = series.getFearlessLocks(gi);
        const seenInGame = new Set();
        for (let si = 0; si < slots.length; si++) {
          const cid = slots[si];
          if (cid === null || cid === undefined) continue;
          const cidStr = String(cid);
          if (series.valid_champion_ids && !series.valid_champion_ids.has(cidStr)) {
            throw new Error("Unknown champion in archive: " + cidStr);
          }
          if (locks[cidStr]) {
            throw new Error("Archive violates Fearless lock: " + cidStr + " reused in Game " + (gi + 1));
          }
          if (seenInGame.has(cidStr)) {
            throw new Error("Archive has duplicate champion " + cidStr + " in Game " + (gi + 1));
          }
          seenInGame.add(cidStr);
          series.games[gi].slots[si] = cidStr;
        }
      }
      return series;
    }
  }

  function createGame5CrisisScenario(validChampionIds) {
    const series = new FearlessDraftSeries({
      format_type: "BO5",
      blue_team: "Cloud9",
      red_team: "TL Honda",
      valid_champion_ids: validChampionIds,
    });
    const presets = [
      [
        "Sion", "Nidalee", "Viktor", "Sivir", "Nami", "Camille",
        "KSante", "Aatrox", "Sejuani", "Vi", "Azir", "Orianna",
        "JarvanIV", "Corki", "Lucian", "Lulu",
        "Kaisa", "Jinx", "Nautilus", "Rell",
      ],
      [
        "Gwen", "Lillia", "Hwei", "Jhin", "Renata", "Sion",
        "Renekton", "Gnar", "LeeSin", "Maokai", "Ahri", "Taliyah",
        "Nidalee", "Corki", "Lucian", "Lulu",
        "Varus", "Ezreal", "Alistar", "Rakan",
      ],
      [
        "Camille", "Nidalee", "Viktor", "Corki", "Nami", "Gwen",
        "Rumble", "Jax", "XinZhao", "Viego", "Sylas", "Yone",
        "Lillia", "Hwei", "Jhin", "Renata",
        "Kalista", "Ashe", "Leona", "Braum",
      ],
      [
        "Sion", "Nidalee", "Viktor", "Jhin", "Nami", "Camille",
        "Ornn", "Ambessa", "Nocturne", "Skarner", "Aurora", "Syndra",
        "Lillia", "Corki", "Lucian", "Lulu",
        "Caitlyn", "Xayah", "Thresh", "Poppy",
      ],
    ];
    for (let gi = 0; gi < presets.length; gi++) {
      series.setActiveGame(gi);
      for (const cid of presets[gi]) {
        series.applyAction(cid, gi);
      }
    }
    series.setActiveGame(4);
    series.coach_notes =
      "BO5 Game 5 Tiebreaker: 40 champions Fearless-locked. " +
      "Notice Sivir, Jhin, Lucian, Viktor, and Jarvan IV were banned in Games 1-4 " +
      "but remain UNLOCKED for Game 5. Try swapping Game 3 Blue ADC (Ashe -> Sivir) " +
      "to watch the Game 5 ADC heatmap & recommendations ripple.";
    series._undo_stack = [];
    series._redo_stack = [];
    return series;
  }

  function _riskLevel(remainingPro, depletionPct) {
    if (remainingPro <= 2 || depletionPct >= 65.0) return "CRITICAL";
    if (remainingPro <= 4 || depletionPct >= 45.0) return "HIGH";
    if (remainingPro <= 7 || depletionPct >= 25.0) return "MODERATE";
    return "LOW";
  }

  function computePoolHeatmap(series, gameIndex, byId, projectedExtraLocks) {
    const locks = new Set(Object.keys(series.getFearlessLocks(gameIndex)));
    if (projectedExtraLocks) {
      for (const id of projectedExtraLocks) locks.add(id);
    }
    const bansDict = series.getGameBans(gameIndex);
    const picksDict = series.getGamePicks(gameIndex);
    const bannedNow = new Set([...bansDict.BLUE, ...bansDict.RED]);
    const pickedNow = new Set([...picksDict.BLUE, ...picksDict.RED]);
    const unavailable = new Set([...locks, ...bannedNow, ...pickedNow]);
    const allChamps = Object.values(byId);

    const rolesSummary = {};
    for (const role of ROLES) {
      const roleChamps = allChamps.filter((c) => c.roles.includes(role));
      const proChamps = roleChamps.filter((c) => c.heuristic_tier === "S" || c.heuristic_tier === "A");
      const lockedInRole = roleChamps.filter((c) => locks.has(c.id)).map((c) => c.id).sort();
      const availableChamps = roleChamps.filter((c) => !unavailable.has(c.id));
      const availablePro = proChamps.filter((c) => !unavailable.has(c.id));

      availableChamps.sort((a, b) => {
        const tw = (TIER_WEIGHT[b.heuristic_tier] || 0) - (TIER_WEIGHT[a.heuristic_tier] || 0);
        if (tw !== 0) return tw;
        const pr = (a.primary_role === role ? 0 : 1) - (b.primary_role === role ? 0 : 1);
        if (pr !== 0) return pr;
        return a.name.localeCompare(b.name);
      });

      const totalPro = Math.max(1, proChamps.length);
      const proDepletionPct = Math.round((1.0 - availablePro.length / totalPro) * 1000) / 10;
      const totalViable = Math.max(1, roleChamps.length);
      const totalDepletionPct = Math.round(((totalViable - availableChamps.length) / totalViable) * 1000) / 10;

      rolesSummary[role] = {
        role,
        total_viable: roleChamps.length,
        pro_meta_total: proChamps.length,
        fearless_locked_count: lockedInRole.length,
        banned_in_game_count: roleChamps.filter((c) => bannedNow.has(c.id)).length,
        picked_in_game_count: roleChamps.filter((c) => pickedNow.has(c.id)).length,
        remaining_viable: availableChamps.length,
        remaining_pro_meta: availablePro.length,
        pro_depletion_pct: proDepletionPct,
        total_depletion_pct: totalDepletionPct,
        risk_level: _riskLevel(availablePro.length, proDepletionPct),
        top_remaining: availableChamps.slice(0, 8).map((c) => c.id),
        locked_champions: lockedInRole,
      };
    }

    const rank = { CRITICAL: 4, HIGH: 3, MODERATE: 2, LOW: 1 };
    let highestRiskRole = ROLES[0];
    for (const r of ROLES) {
      const curr = rolesSummary[r];
      const best = rolesSummary[highestRiskRole];
      if (
        rank[curr.risk_level] > rank[best.risk_level] ||
        (rank[curr.risk_level] === rank[best.risk_level] &&
          curr.pro_depletion_pct > best.pro_depletion_pct)
      ) {
        highestRiskRole = r;
      }
    }

    return {
      game_number: gameIndex + 1,
      fearless_locked_total: locks.size,
      highest_risk_role: highestRiskRole,
      roles: rolesSummary,
    };
  }

  function computeNextGamePlanner(series, gameIndex, byId) {
    if (gameIndex + 1 >= series.max_games) {
      const heatmap = computePoolHeatmap(series, gameIndex, byId);
      const alerts = [];
      for (const role of ROLES) {
        const r = heatmap.roles[role];
        if (r.risk_level === "CRITICAL" || r.risk_level === "HIGH") {
          alerts.push(
            `FINAL GAME ${role} PINCH (${r.risk_level}): Only ${r.remaining_pro_meta} S/A-tier options remain (${r.top_remaining.slice(0, 4).join(", ")}).`
          );
        }
      }
      return {
        is_final_game: true,
        target_game_number: gameIndex + 1,
        projected_heatmap: heatmap,
        alerts: alerts.length ? alerts : ["Final game pools balanced; prioritize comfort & flex denial."],
      };
    }

    const picksNow = series.getGamePicks(gameIndex);
    const extra = new Set([...picksNow.BLUE, ...picksNow.RED]);
    const projected = computePoolHeatmap(series, gameIndex + 1, byId, extra);
    const alerts = [];
    for (const role of ROLES) {
      const r = projected.roles[role];
      if (r.risk_level === "CRITICAL" || r.risk_level === "HIGH") {
        alerts.push(
          `Game ${gameIndex + 2} ${role} Pinch (${r.risk_level}): ${r.remaining_pro_meta}/${r.pro_meta_total} S/A-tier left. Top survivors: ${r.top_remaining.slice(0, 3).join(", ")}.`
        );
      }
    }
    if (!alerts.length) {
      alerts.push(
        `Game ${gameIndex + 2} pools healthy across all 5 roles (${projected.fearless_locked_total} projected locks).`
      );
    }
    return {
      is_final_game: false,
      target_game_number: gameIndex + 2,
      projected_heatmap: projected,
      alerts,
    };
  }

  function _coveredRoles(teamPickIds, byId) {
    const covered = new Set();
    for (const cid of teamPickIds) {
      const champ = byId[cid];
      if (!champ) continue;
      let assigned = false;
      for (const role of champ.roles) {
        if (!covered.has(role)) {
          covered.add(role);
          assigned = true;
          break;
        }
      }
      if (!assigned && champ.roles.length) {
        covered.add(champ.roles[0]);
      }
    }
    return covered;
  }

  function recommendDraftActions(series, gameIndex, byId, limit) {
    const maxItems = limit || 6;
    const slot = series.getCurrentSlot(gameIndex);
    if (!slot) {
      return { slot: null, recommendations: [], note: `Game ${gameIndex + 1} draft complete.` };
    }

    const side = slot.side;
    const oppSide = side === "BLUE" ? "RED" : "BLUE";
    const action = slot.action;
    const unavailable = series.getUnavailableInGame(gameIndex);
    const heatmap = computePoolHeatmap(series, gameIndex, byId);

    const picks = series.getGamePicks(gameIndex);
    const ownPicks = picks[side];
    const oppPicks = picks[oppSide];
    const ownCovered = _coveredRoles(ownPicks, byId);
    const oppCovered = _coveredRoles(oppPicks, byId);
    const ownOpen = ROLES.filter((r) => !ownCovered.has(r));
    const oppOpen = ROLES.filter((r) => !oppCovered.has(r));

    const ownAd = ownPicks.filter((cid) => byId[cid] && byId[cid].damage_type === "AD").length;
    const ownAp = ownPicks.filter((cid) => byId[cid] && byId[cid].damage_type === "AP").length;
    const ownHasEngage = ownPicks.some(
      (cid) => byId[cid] && byId[cid].archetypes.includes("Engage")
    );

    const scored = [];
    for (const cid of Object.keys(byId).sort()) {
      if (unavailable.has(cid)) continue;
      const champ = byId[cid];
      let score = TIER_WEIGHT[champ.heuristic_tier] || 8.0;
      const reasons = [`Tier-${champ.heuristic_tier} meta baseline (${champ.primary_role})`];

      if (action === "PICK") {
        const matchingOpen = champ.roles.filter((r) => ownOpen.includes(r));
        if (!matchingOpen.length && ownOpen.length) continue;
        const bestRole = matchingOpen.length ? matchingOpen[0] : champ.primary_role;
        if (matchingOpen.length) {
          score += champ.primary_role === bestRole ? 18.0 : 12.0;
          reasons.push(`Fills open ${bestRole} slot for ${side}`);
        }
        if (champ.is_flex && slot.phase === 1) {
          score += 8.0;
          reasons.push(`Phase-1 flex ambiguity (${champ.roles.join("/")})`);
        }
        if (champ.damage_type === "AP" && ownAd >= 2 && ownAp === 0) {
          score += 10.0;
          reasons.push("Balances heavy-AD draft with magic threat");
        } else if (champ.damage_type === "AD" && ownAp >= 2 && ownAd === 0) {
          score += 10.0;
          reasons.push("Balances heavy-AP draft with physical DPS");
        }
        if (!ownHasEngage && champ.archetypes.includes("Engage")) {
          score += 9.0;
          reasons.push("Adds primary Engage / teamfight initiation");
        }
        const roleHeat = heatmap.roles[bestRole];
        if (roleHeat.risk_level === "CRITICAL" || roleHeat.risk_level === "HIGH") {
          score += 14.0;
          reasons.push(
            `Secures scarce ${bestRole} (${roleHeat.risk_level} risk, ${roleHeat.remaining_pro_meta} S/A left)`
          );
        }
      } else {
        const oppNeed = champ.roles.filter((r) => oppOpen.includes(r));
        if (!oppNeed.length && oppOpen.length) score -= 10.0;
        if (oppNeed.length) {
          const targetRole = oppNeed[0];
          score += 16.0;
          reasons.push(`Denies ${oppSide}'s open ${targetRole} slot`);
          const roleHeat = heatmap.roles[targetRole];
          if (roleHeat.risk_level === "CRITICAL" || roleHeat.risk_level === "HIGH") {
            score += 15.0;
            reasons.push(
              `Pinch ban: ${targetRole} pool is ${roleHeat.risk_level} (${roleHeat.remaining_pro_meta} S/A left)`
            );
          }
        }
        if (champ.is_flex) {
          score += 7.0;
          reasons.push(`Removes multi-role flex (${champ.roles.join("/")})`);
        }
      }

      scored.push({
        champion_id: champ.id,
        name: champ.name,
        primary_role: champ.primary_role,
        roles: champ.roles,
        damage_type: champ.damage_type,
        heuristic_tier: champ.heuristic_tier,
        score: Math.round(score),
        reasons,
      });
    }

    scored.sort((a, b) => {
      if (b.score !== a.score) return b.score - a.score;
      return a.champion_id < b.champion_id ? -1 : a.champion_id > b.champion_id ? 1 : 0;
    });

    return {
      slot,
      own_open_roles: ownOpen,
      opp_open_roles: oppOpen,
      recommendations: scored.slice(0, maxItems),
    };
  }

  async function buildCoachReport(series, byId, meta) {
    const m = meta || {};
    const gi = m.gameIndex !== undefined && m.gameIndex !== null ? m.gameIndex : series.active_game_index;
    const heatmap = computePoolHeatmap(series, gi, byId);
    const nextPlan = computeNextGamePlanner(series, gi, byId);
    const recs = recommendDraftActions(series, gi, byId, 5);

    const roleRiskLevels = {};
    for (const r of Object.keys(heatmap.roles).sort()) {
      roleRiskLevels[r] = heatmap.roles[r].risk_level;
    }

    const corePayload = {
      schema: "draftpilot.coach_report.v1",
      ddragon_version: String(m.ddragon_version || "unknown"),
      data_source: String(m.data_source || "UNKNOWN"),
      format_type: series.format_type,
      blue_team: series.blue_team,
      red_team: series.red_team,
      active_game_number: gi + 1,
      fearless_locked_count: heatmap.fearless_locked_total,
      fearless_locked_ids: Object.keys(series.getFearlessLocks(gi)).sort(),
      highest_risk_role: heatmap.highest_risk_role,
      role_risk_levels: roleRiskLevels,
      top_recommendations: recs.recommendations.map((r) => ({
        champion_id: r.champion_id,
        score: r.score,
        primary_role: r.primary_role,
      })),
      games: series.games.map((g) => ({ game_number: g.game_number, slots: [...g.slots] })),
    };

    const canonicalSha256 = await webCryptoSha256Hex(corePayload);
    return {
      report: corePayload,
      heatmap,
      next_game_planner: nextPlan,
      recommendations: recs,
      canonical_sha256: canonicalSha256,
    };
  }

  return {
    ROLES,
    DRAFT_SEQUENCE,
    ARCHIVE_SCHEMA,
    FearlessDraftSeries,
    indexChampions,
    createGame5CrisisScenario,
    computePoolHeatmap,
    computeNextGamePlanner,
    recommendDraftActions,
    canonicalJson,
    webCryptoSha256Hex,
    buildCoachReport,
  };
}));
