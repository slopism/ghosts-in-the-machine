const fs = require("fs");
const models = ["gemini", "grok", "gpt", "claude", "deepseek"];
const merges = { the_creature: "frankensteins_creature" };
const scores = {};

for (const m of models) {
  const data = JSON.parse(fs.readFileSync(`${m}.json`, "utf8"));
  const ranking = data.ranking;
  ranking.forEach((entry, i) => {
    const pts = 13 - i;
    const id = merges[entry.id] || entry.id;
    if (!scores[id]) scores[id] = { total: 0, votes: {} };
    scores[id].total += pts;
    scores[id].votes[m] = (scores[id].votes[m] || 0) + pts;
  });
}

const sorted = Object.entries(scores)
  .sort((a, b) => b[1].total - a[1].total)
  .map(([id, data], i) => ({
    rank: i + 1,
    id,
    total: data.total,
    votes: data.votes
  }));

console.log("Rank | Character            | Total | gemini | grok | gpt | claude | deepseek");
console.log("-----|----------------------|-------|--------|------|-----|--------|--------");
for (const r of sorted) {
  const v = r.votes;
  console.log(
    String(r.rank).padStart(4) + " | " +
    r.id.padEnd(20) + " | " +
    String(r.total).padStart(5) + " | " +
    String(v.gemini || "-").padStart(6) + " | " +
    String(v.grok || "-").padStart(4) + " | " +
    String(v.gpt || "-").padStart(3) + " | " +
    String(v.claude || "-").padStart(6) + " | " +
    String(v.deepseek || "-").padStart(6)
  );
}
console.log("\n--- TOP 13 ---");
sorted.slice(0, 13).forEach(r => console.log(r.rank + ". " + r.id + " (" + r.total + ")"));
console.log("\n--- BELOW THE LINE ---");
sorted.slice(13).forEach(r => console.log(r.rank + ". " + r.id + " (" + r.total + ")"));

// Build proposal index: id -> { metadata, proposedBy[] }
const proposals = {};
for (const m of models) {
  const data = JSON.parse(fs.readFileSync(`../1-proposals/${m}.json`, "utf8"));
  for (const c of data.characters) {
    const id = merges[c.id] || c.id;
    if (!proposals[id]) {
      proposals[id] = {
        displayName: c.displayName,
        description: c.description,
        origin: c.origin,
        tradition: c.tradition,
        archetype: c.archetype,
        proposedBy: []
      };
    }
    proposals[id].proposedBy.push(m);
  }
}

// Also check voting gap proposals for characters that weren't in Phase 1
for (const m of models) {
  const data = JSON.parse(fs.readFileSync(`${m}.json`, "utf8"));
  if (!data.gaps) continue;
  for (const g of data.gaps) {
    if (!g.proposal) continue;
    const id = merges[g.proposal.id] || g.proposal.id;
    if (!proposals[id]) {
      proposals[id] = {
        displayName: g.proposal.displayName,
        description: g.proposal.description,
        origin: g.proposal.origin,
        tradition: g.proposal.tradition,
        archetype: g.proposal.archetype,
        proposedBy: [`${m} (gap)`]
      };
    }
  }
}

const top13 = sorted.slice(0, 13);
const roster = top13.map(r => {
  const p = proposals[r.id] || {};
  return {
    id: r.id,
    displayName: p.displayName || r.id,
    description: p.description || "",
    origin: p.origin || "",
    tradition: p.tradition || "",
    archetype: p.archetype || "",
    rank: r.rank,
    score: r.total,
    votes: r.votes,
    proposedBy: p.proposedBy || []
  };
});

fs.writeFileSync("../2-roster.json", JSON.stringify(roster, null, 2) + "\n");
console.log("\n=> 2-roster.json written (" + roster.length + " characters)");
