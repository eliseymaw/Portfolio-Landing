'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { run, scenario } = require('./followup.js');
const build = require('./build-workflow.cjs');
const text = name => fs.readFileSync(path.join(__dirname, name), 'utf8').replace(/\r\n/g, '\n');
const modes = ['reply', 'booking', 'accepted', 'optout', 'noConsent'];
const [yes, quote, due, replay, reply, due2] = scenario('reply');
const due3 = { ...due, id: 'D3', step: 3, at: '2026-12-21T14:05:00Z' };
const last = events => run(events).timeline.at(-1);

test('empty history is idle and the first grant alone creates no pending steps', () => {
  assert.equal(run([]).status, 'waiting');
  assert.equal(run([yes]).consent, true);
  assert.deepEqual(run([yes]).pending, []);
});

test('open quote creates a 24h / 72h / 168h demonstration cadence', () => {
  const state = run([yes, quote]);
  assert.equal(state.status, 'active');
  assert.deepEqual(state.pending, [1, 2, 3]);
  assert.deepEqual(state.dueAt, [due, due2, due3].map(e => new Date(e.at).toISOString()));
  assert.equal(state.dryRuns, 0);
});

test('reply after the first dry run cancels two steps and blocks a later callback', () => {
  const result = run(scenario('reply'));
  assert.equal(result.status, 'stopped');
  assert.equal(result.stopReason, 'reply');
  assert.deepEqual(result.timeline.map(e => e.action),
    ['recorded', 'recorded', 'dry_run', 'duplicate', 'stopped', 'blocked']);
  assert.deepEqual(result.pending, []);
  assert.deepEqual(result.cancelled, [2, 3]);
  assert.deepEqual([result.dryRuns, result.duplicates, result.blocked], [1, 1, 1]);
  assert.equal(result.timeline.at(-1).reason, 'reply');
});

for (const mode of ['booking', 'accepted', 'optout']) {
  test(mode + ' before the first due prevents all three follow-ups', () => {
    const s = run(scenario(mode));
    assert.equal(s.stopReason, mode);
    assert.deepEqual(s.cancelled, [1, 2, 3]);
    assert.deepEqual(s.pending, []);
    assert.deepEqual([s.dryRuns, s.blocked], [0, 1]);
    assert.equal(s.consent, mode !== 'optout');
  });
}

test('absent or ambiguous consent never permits a follow-up', () => {
  const s = run(scenario('noConsent'));
  assert.equal(s.dryRuns, 0);
  assert.equal(s.stopReason, 'no_consent');
  assert.deepEqual(s.cancelled, []);
  for (const granted of ['true', 1, null, undefined]) {
    assert.throws(() => run([{ ...yes, granted }, quote, due]), /consent/);
  }
  assert.equal(run([{ ...yes, granted: false }, quote, due]).stopReason, 'optout');
});

test('a consent grant or reopened quote cannot resurrect a stop', () => {
  const events = scenario('optout').slice(0, 3);
  const granted = { ...yes, id: 'C2', at: '2026-12-15T12:00:00Z' };
  const again = { ...quote, id: 'Q2', at: '2026-12-15T12:01:00Z' };
  const s = run([...events, granted, again, due]);
  assert.equal(s.consent, false);
  assert.equal(s.status, 'stopped');
  assert.equal(s.dryRuns, 0);
});

test('a later opt-out takes precedence over a prior reply', () => {
  const optout = { ...reply, type: 'optout', id: 'X1', at: '2026-12-16T17:00:00Z' };
  const s = run([yes, quote, due, reply, optout, due2]);
  assert.equal(s.stopReason, 'optout');
  assert.equal(s.consent, false);
  assert.deepEqual(s.cancelled, [2, 3]);
});

test('a pre-existing booking and closed quote never arm a sequence', () => {
  const before = { ...reply, type: 'booking', at: '2026-12-14T13:00:00Z' };
  for (const batch of [[before, yes, quote, due], [yes, { ...quote, status: 'accepted' }, due],
                       [yes, { ...quote, status: 'closed' }, due]]) {
    const s = run(batch);
    assert.equal(s.dryRuns, 0);
    assert.equal(s.status, 'stopped');
    assert.deepEqual(s.dueAt, []);
  }
});

test('a same-instant booking takes priority over a due in either input order', () => {
  const booking = { ...reply, type: 'booking', at: due.at.replace('Z', '.000Z') };
  for (const pair of [[booking, due], [due, booking]]) {
    const s = run([yes, quote, ...pair]);
    assert.deepEqual([s.stopReason, s.blocked, s.dryRuns], ['booking', 1, 0]);
  }
});

test('delayed stop is honored, delayed grant and due are ignored or blocked', () => {
  const late = { ...reply, at: '2026-12-14T13:00:00Z' };
  assert.equal(run([yes, quote, due, late, due2]).dryRuns, 1);
  assert.equal(last([yes, quote, { ...yes, id: 'late' }]).reason, 'stale');
  assert.equal(last([yes, quote, due2, due]).reason, 'stale');
});

test('exact retry and a new ID for the same quote step both leave one dry run', () => {
  const s = run([yes, quote, due, replay, { ...due, id: 'retry' }, { ...quote, id: 'r', at: due.at }]);
  assert.equal(s.dryRuns, 1);
  assert.deepEqual(s.pending, [2, 3]);
  assert.equal(s.duplicates, 3);
  assert.deepEqual(s.timeline.slice(-3).map(e => e.reason), ['event_replay', 'step_replay', 'existing_quote']);
});

test('missed prerequisite, absent open quote and premature callback all fail closed', () => {
  assert.equal(last([due]).reason, 'no_consent');
  assert.equal(last([yes, due]).reason, 'no_quote');
  assert.equal(last([yes, quote, due2]).reason, 'out_of_sequence');
  const early = { ...due, id: 'early', at: '2026-12-15T14:04:59.999Z' };
  assert.equal(last([yes, quote, early]).reason, 'too_early');
  assert.equal(last([yes, quote, early, due]).action, 'dry_run');
});

test('the third distinct eligible step completes the sequence', () => {
  const s = run([yes, quote, due, due2, due3, { ...due3, id: 'D4' }]);
  assert.equal(s.status, 'complete');
  assert.deepEqual([s.dryRuns, s.duplicates], [3, 1]);
  assert.deepEqual(s.pending, []);
});

test('malformed items, unknown rules, mixed quotes and conflicting IDs throw', () => {
  for (const invalid of [null, { ...quote, id: '' }, { ...quote, type: 'unknown' },
      { ...quote, status: undefined }, { ...quote, at: 'not an instant' },
      { ...quote, at: '2026-02-31T14:05:00Z' }, { ...quote, at: '2026-12-14T14:05:00' },
      { ...due, step: 4 }, { ...due, step: '1' }, { ...due, quoteId: 'Q-9999' },
      { ...quote, id: yes.id }]) {
    assert.throws(() => run([yes, invalid]), TypeError);
  }
  assert.throws(() => run(null), TypeError);
  assert.throws(() => scenario('live'), TypeError);
});

test('decisions are deterministic, inputs never mutate, unexpected metadata is discarded', () => {
  const data = Object.freeze(scenario('reply').map(e => Object.freeze({ ...e, note: 'omit-me' })));
  const a = run(data);
  assert.deepEqual(a, run(data));
  assert.equal(JSON.stringify(a).includes('omit-me'), false);
  a.cancelled.length = 0;
  assert.deepEqual(run(scenario('reply')).cancelled, [2, 3]);
});

test('classic browser script and CommonJS match at every scenario prefix without host APIs', () => {
  const context = { window: {} };
  vm.runInNewContext(text('followup.js'), context);
  const browser = context.window.QuoteFollowup;
  for (const mode of modes) {
    const events = scenario(mode);
    assert.deepEqual(JSON.parse(JSON.stringify(browser.scenario(mode))), events);
    for (let i = 0; i <= events.length; i++) {
      const prefix = events.slice(0, i);
      assert.deepEqual(JSON.parse(JSON.stringify(browser.run(prefix))), run(prefix));
    }
  }
});

test('generated manual-only workflow and paste-ready code match this library', () => {
  const workflow = JSON.parse(text('n8n-dry-run.json'));
  assert.deepEqual(workflow, build().workflow);
  assert.equal(workflow.active, false);
  assert.deepEqual(workflow.nodes.map(n => n.type),
    ['n8n-nodes-base.manualTrigger', 'n8n-nodes-base.code', 'n8n-nodes-base.code']);
  assert.equal(workflow.nodes[2].parameters.jsCode, text('n8n-code.txt'));
  for (const [index, node] of workflow.nodes.entries()) {
    assert.equal('credentials' in node, false);
    if (index < 2) assert.equal(workflow.connections[node.name].main[0][0].node, workflow.nodes[index + 1].name);
  }
});

test('both generated Code bodies replay all five scenarios with simulated n8n input', () => {
  const { nodes } = JSON.parse(text('n8n-dry-run.json'));
  const invoke = (node, items) => vm.runInNewContext(
    '(function () { ' + node.parameters.jsCode + '\n})()', { $input: { all: () => items } }
  );
  const input = invoke(nodes[1], [{ json: {} }]);
  const rows = JSON.parse(JSON.stringify(invoke(nodes[2], input)));
  assert.equal(rows.length, modes.length);
  for (const [i, row] of rows.entries()) {
    const name = row.json.scenario;
    assert.deepEqual(row.json, { scenario: name, ...run(scenario(name)) });
    assert.equal(row.pairedItem.item, i);
  }
  assert.deepEqual(rows.map(row => row.json.scenario).sort(), [...modes].sort());
});
