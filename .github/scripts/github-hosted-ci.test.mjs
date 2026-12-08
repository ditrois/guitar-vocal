import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const source=readFileSync(new URL('../workflows/test.yml',import.meta.url),'utf8');

test('every CI job uses standard GitHub-hosted Ubuntu without custom routing',()=>{
 const runners=[...source.matchAll(/^\s+runs-on:\s*(.+)$/gm)].map(match=>match[1]);
 assert.deepEqual(runners,['ubuntu-latest','ubuntu-latest','ubuntu-latest']);
 assert.doesNotMatch(source,/self-hosted|ditrois-ci-ovh|ditrois-deploy-ovh|pull_request_target/);
});

test('hosted CI retains Python tests and read-only checkout',()=>{
 assert.match(source,/^permissions:\n  contents: read$/m);
 assert.match(source,/uses: actions\/setup-python@[a-f0-9]{40}/);
 assert.match(source,/python-version: "3.11"/);
 assert.match(source,/pytest -m 'not e2e'/);
 assert.equal([...source.matchAll(/uses: actions\/checkout@/g)].length,[...source.matchAll(/persist-credentials: false/g)].length);
});
