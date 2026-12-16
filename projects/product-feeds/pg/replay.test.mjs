import assert from 'node:assert/strict';
import { test, before, after, beforeEach } from 'node:test';
import { apply, fresh, load, read, replay, snapshot } from './replay.mjs';

let db;
before(async () => { db = await fresh(); });
after(async () => { await db.close(); });
beforeEach(async () => {
  await db.exec('TRUNCATE price, feed_head');
  const first = await apply(db, load('01-launch.json'));
  assert.deepEqual(first, {result: 'applied', price_writes: 3});
});

test('each of the nine PostgreSQL decisions and complete price snapshots matches SQLite', async () => {
  const report = await replay();
  assert.equal(report.matched_sqlite, 9);
  assert.deepEqual(report.attempts, JSON.parse(read('./report.json')).attempts);
  assert.equal(report.attempts.reduce((sum, item) => sum + item.price_writes, 0), 5);
});

test('row order changes never manufacture a second version', async () => {
  const before = await snapshot(db);
  const data = load('01-launch.json');
  data.offers.reverse();
  assert.equal((await apply(db, data)).result, 'replay');
  assert.deepEqual(await snapshot(db), before);
});

test('the same SKU and market for a different partner have separate revision and price', async () => {
  const before = await snapshot(db);
  const patch = { ...load('02-french-promo.json'), partner: 'OTHER', revision: 1 };
  assert.equal((await apply(db, patch)).price_writes, 1);
  assert.deepEqual(await snapshot(db), before);
  const res = await db.query("SELECT minor::int FROM price WHERE partner='OTHER'");
  assert.deepEqual(res.rows, [{minor: 4490}]);
});

test('a price constraint failure rolls back the preceding revision update', async () => {
  const before = await snapshot(db);
  await db.exec('ALTER TABLE price ADD CONSTRAINT pretend_failure CHECK (minor <> 4490)');
  const patch = load('02-french-promo.json');
  try {
    await assert.rejects(apply(db, patch), {code: '23514'});
    assert.deepEqual(await snapshot(db), before);
  } finally { await db.exec('ALTER TABLE price DROP CONSTRAINT pretend_failure'); }
  assert.equal((await apply(db, patch)).result, 'applied');
});

test('malformed prices, additional fields and invalid revisions leave row versions intact', async () => {
  const before = await snapshot(db);
  const patch = load('02-french-promo.json');
  for (const price of [null, 44.90, '4,90', '4.999', '0.00', '-1.00']) {
    const data = { ...patch, offers: [{ ...patch.offers[0], price }] };
    assert.equal((await apply(db, data)).result, 'invalid_price');
  }
  for (const revision of [0, -1, false, '101', {}]) {
    assert.equal((await apply(db, { ...patch, revision })).result, 'invalid_revision');
  }
  assert.equal((await apply(db, { ...patch, extra: true })).result, 'invalid_envelope');
  assert.deepEqual(await snapshot(db), before);
});
