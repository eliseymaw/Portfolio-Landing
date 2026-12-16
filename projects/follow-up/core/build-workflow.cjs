// Optional local build step. The two generated Code node bodies need no imports.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const demo = require('./followup.js');
const names = ['reply', 'booking', 'optout', 'accepted', 'noConsent'];
const file = name => path.join(__dirname, name);

function build() {
  const library = fs.readFileSync(file('followup.js'), 'utf8').replace(/\r\n/g, '\n');
  const [logic, exports] = library.split('// Host exports');
  if (!exports) throw new Error('Host export marker missing');
  const adapter = logic.trimEnd() + '\n\n' + [
    '// n8n Code node, JavaScript, Run Once for All Items.',
    '// Each item is an independent simulation with its full single-quote history.',
    'return $input.all().map(({ json }, index) => ({',
    '  json: { scenario: json.scenario, ...QuoteFollowup.run(json.events) },',
    '  pairedItem: { item: index },',
    '}));',
    '',
  ].join('\n');

  const histories = names.map(name => ({ scenario: name, events: demo.scenario(name) }));
  const fixtures = '// Fictional examples only. Each is an independent replay.\nconst histories = ' +
    JSON.stringify(histories, null, 2) + ';\nreturn histories.map(json => ({ json, pairedItem: { item: 0 } }));\n';

  const codeNode = (id, name, x, jsCode) => ({
    id, name, type: 'n8n-nodes-base.code', typeVersion: 2, position: [x, 0],
    parameters: { mode: 'runOnceForAllItems', language: 'javaScript', jsCode },
  });
  const first = 'Start manual demo';
  const sample = 'Five synthetic histories';
  const decide = 'Check follow-ups locally';
  const link = node => ({ main: [[{ node, type: 'main', index: 0 }]] });
  const workflow = {
    name: 'Quote follow-up decisions (offline dry run)',
    active: false,
    nodes: [
      { id: '39cc10af-d53d-46a9-9b99-1b63018ee6f3', name: first,
        type: 'n8n-nodes-base.manualTrigger', typeVersion: 1, position: [0, 0], parameters: {} },
      codeNode('7621073d-e260-48c6-b58c-915dbd6d40fd', sample, 260, fixtures),
      codeNode('626747ea-b4c2-42f3-a823-6327d432454a', decide, 520, adapter),
    ],
    connections: { [first]: link(sample), [sample]: link(decide) },
    settings: { executionOrder: 'v1' },
  };
  return { workflow, adapter };
}

if (require.main === module) {
  const { workflow, adapter } = build();
  fs.writeFileSync(file('n8n-code.txt'), adapter);
  fs.writeFileSync(file('n8n-dry-run.json'), JSON.stringify(workflow, null, 2) + '\n');
}
module.exports = build;
