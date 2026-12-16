// Offline decision simulator. Every run consumes the complete history of ONE quote.
const QuoteFollowup = (() => {
  'use strict';

  // Demonstration policy only. The caller supplies due events, never a timer.
  const offsets = [24, 72, 168];
  const steps = [1, 2, 3];
  const stopLabels = {
    reply: 'Customer replied',
    booking: 'Job booked',
    accepted: 'Quote accepted',
    optout: 'Do not contact',
    no_consent: 'No affirmative consent',
    closed: 'Quote closed',
  };
  const supported = new Set(['consent', 'quote', 'due', 'reply', 'booking', 'accepted', 'optout', 'closed']);
  const stopTypes = new Set(['reply', 'booking', 'accepted', 'optout', 'closed']);
  const key = /^[a-z0-9][a-z0-9._:-]{0,95}$/i;

  function validate(e, quoteId) {
    if (!e || !supported.has(e.type)) throw new TypeError('Unknown event type');
    for (const id of [e.id, e.quoteId]) {
      if (typeof id !== 'string' || !key.test(id)) throw new TypeError('An event ID and quote ID are required');
    }
    if (e.quoteId !== quoteId) throw new TypeError('Only one quote per history');
    if (typeof e.at !== 'string' || !/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{3})?Z$/.test(e.at) ||
        !Number.isFinite(Date.parse(e.at)) ||
        new Date(e.at).toISOString() !== (e.at.includes('.') ? e.at : e.at.slice(0, -1) + '.000Z')) {
      throw new TypeError('Use a valid ISO UTC timestamp');
    }
    if (e.type === 'due' && !steps.includes(e.step)) throw new TypeError('Invalid follow-up step');
    if (e.type === 'consent' && typeof e.granted !== 'boolean') throw new TypeError('Explicit consent flag required');
    if (e.type === 'quote' && !['open', 'accepted', 'closed'].includes(e.status)) {
      throw new TypeError('Explicit quote status required');
    }
  }

  function run(events) {
    if (!Array.isArray(events)) throw new TypeError('Expected an array of events');
    const quoteId = events[0]?.quoteId ?? null;
    const s = {
      quoteId, status: 'waiting', stopReason: null, consent: false,
      dryRuns: 0, duplicates: 0, blocked: 0, pending: [], cancelled: [],
      dueAt: [], timeline: [],
    };
    const seen = new Map();
    const completed = new Set();
    const stopInstants = new Set();
    for (const e of events) {
      validate(e, quoteId);
      if (stopTypes.has(e.type) || (e.type === 'consent' && !e.granted) ||
          (e.type === 'quote' && e.status !== 'open')) stopInstants.add(Date.parse(e.at));
    }
    let latest = -Infinity;

    function stop(why, log) {
      if (why === 'optout') s.consent = false;
      if (s.stopReason && why !== 'optout') {
        return log('ignored', s.stopReason, 'Already stopped. No follow-ups reopened.');
      }
      s.cancelled.push(...s.pending);
      s.pending = [];
      s.status = 'stopped';
      s.stopReason = why;
      return log('stopped', why, stopLabels[why] + '. No further follow-ups.');
    }

    for (const e of events) {
      const { id, type, at, step } = e;
      const time = Date.parse(at);
      const log = (action, reason, label) => {
        if (action === 'duplicate') s.duplicates++;
        if (action === 'blocked') s.blocked++;
        const row = { id, type, at, quoteId, action, reason, label };
        if (type === 'due') row.step = step;
        if (type === 'consent') row.granted = e.granted;
        if (type === 'quote') row.status = e.status;
        s.timeline.push(row);
      };
      const signature = JSON.stringify([type, time, step, e.granted, e.status]);
      if (seen.has(id)) {
        if (seen.get(id) !== signature) throw new TypeError('Conflicting payloads for one event ID');
        log('duplicate', 'event_replay', 'Replay ignored. This event was already processed.');
        continue;
      }
      seen.set(id, signature);
      const stale = time < latest;
      latest = Math.max(latest, time);
      // A late stop still counts. A late consent, quote or due cannot move time back.
      if (type === 'optout' || (type === 'consent' && !e.granted)) {
        stop('optout', log);
      } else if (stopTypes.has(type)) {
        stop(type, log);
      } else if (type === 'quote' && e.status !== 'open') {
        stop(e.status, log);
      } else if (s.stopReason) {
        log(type === 'due' ? 'blocked' : 'ignored', s.stopReason, stopLabels[s.stopReason] + '. Follow-up suppressed.');
      } else if (stale) {
        log(type === 'due' ? 'blocked' : 'ignored', 'stale', 'Out-of-order event ignored.');
      } else if (type === 'consent') {
        s.consent = true;
        log('recorded', 'consent', 'Customer opted in to quote follow-ups.');
      } else if (type === 'quote') {
        if (s.dueAt.length) {
          log('duplicate', 'existing_quote', 'Quote already recorded. No new follow-ups.');
        } else if (!s.consent) {
          stop('no_consent', log);
        } else {
          s.status = 'active';
          s.pending = steps.slice();
          s.dueAt = offsets.map(h => new Date(time + h * 3600000).toISOString());
          log('recorded', 'open_quote', 'Open quote recorded. Three follow-ups pending.');
        }
      } else if (completed.has(step)) {
        log('duplicate', 'step_replay', 'Step already simulated. No second follow-up.');
      } else if (stopInstants.has(time)) {
        log('blocked', 'simultaneous_stop', 'Stop at the same instant. Follow-up suppressed.');
      } else if (!s.consent || !s.dueAt.length) {
        log('blocked', s.consent ? 'no_quote' : 'no_consent', 'Missing consent or open quote.');
      } else if (step !== s.pending[0]) {
        log('blocked', 'out_of_sequence', 'An earlier step is still pending.');
      } else if (time < Date.parse(s.dueAt[step - 1])) {
        log('blocked', 'too_early', 'This follow-up is not due yet.');
      } else {
        completed.add(step);
        s.pending.shift();
        s.dryRuns++;
        if (!s.pending.length) s.status = 'complete';
        log('dry_run', 'eligible', 'Follow-up ' + step + ' eligible. Dry run only.');
      }
    }
    return s;
  }

  function scenario(name = 'reply') {
    const event = (id, type, at, fields) => ({ id, type, at, quoteId: 'Q-1042', ...fields });
    const consent = event('C1', 'consent', '2026-12-14T14:00:00Z', { granted: true });
    const quote = event('Q1', 'quote', '2026-12-14T14:05:00Z', { status: 'open' });
    const first = event('D1', 'due', '2026-12-15T14:05:00Z', { step: 1 });
    const second = event('D2', 'due', '2026-12-17T14:05:00Z', { step: 2 });
    if (name === 'reply') {
      return [consent, quote, first, { ...first },
        event('R1', 'reply', '2026-12-15T14:12:00Z'), second];
    }
    if (['booking', 'optout', 'accepted'].includes(name)) {
      return [consent, quote, event('S1', name, '2026-12-14T16:30:00Z'), first];
    }
    if (name === 'noConsent') return [quote, first];
    throw new TypeError('Unknown demonstration scenario');
  }

  return Object.freeze({ run, scenario });
})();

// Host exports
if (typeof window !== 'undefined') window.QuoteFollowup = QuoteFollowup;
if (typeof module !== 'undefined' && module.exports) module.exports = QuoteFollowup;
