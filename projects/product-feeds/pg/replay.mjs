import { PGlite } from '@electric-sql/pglite';
import { readFileSync, writeFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import assert from 'node:assert/strict';

export const read = path => readFileSync(new URL(path, import.meta.url), 'utf8');
export const load = name => JSON.parse(read('../samples/' + name));
export async function fresh() {
  const db = new PGlite();
  await db.exec(read('./patch.sql'));
  return db;
}

export async function apply(db, patch) {
  return (await db.query('SELECT * FROM apply_patch($1::jsonb)', [JSON.stringify(patch)])).rows[0];
}

export async function snapshot(db) {
  // Include row versions to catch rewrites of unchanged data.
  return (await db.query("SELECT h.revision::int, h.xmin::text AS head_version, " +
    "p.xmin::text AS price_version, p.market, p.currency, p.minor::text " +
    "FROM price p JOIN feed_head h USING(partner) WHERE p.partner='DEMO' ORDER BY p.market")).rows;
}

export async function replay() {
  const db = await fresh();
  try {
    const engine = (await db.query('SELECT version() AS version')).rows[0].version;
    const sqlite = JSON.parse(read('../report.json')).attempts;
    const attempts = [];
    for (const {file, sqlite_writes, ...expected} of sqlite) {
      const before = await snapshot(db);
      const decision = await apply(db, load(file));
      const after = await snapshot(db);
      if (decision.result !== 'applied') assert.deepEqual(after, before);
      const prices = Object.fromEntries(after.map(r => [r.market,
        r.currency + ' ' + r.minor.padStart(3, '0').slice(0, -2) + '.' + r.minor.padStart(2, '0').slice(-2)]));
      const actual = { ...decision, revision: after[0].revision, prices };
      assert.deepEqual(actual, expected, 'SQLite mismatch for ' + file);
      attempts.push({file, ...actual});
    }
    return {engine, matched_sqlite: attempts.length, attempts};
  } finally { await db.close(); }
}

if (process.argv[1] && pathToFileURL(process.argv[1]).href === import.meta.url) {
  const report = JSON.stringify(await replay(), null, 2) + '\n';
  if (process.argv.includes('--save')) writeFileSync(new URL('./report.json', import.meta.url), report);
  process.stdout.write(report);
}
