import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const read=path=>readFileSync(new URL('../../'+path,import.meta.url),'utf8');
test('CI is read-only, has no privileged PR trigger, and pins every action',()=>{
 const workflow=read('.github/workflows/test.yml');
 assert.match(workflow,/^permissions:\n  contents: read$/m);
 assert.doesNotMatch(workflow,/pull_request_target|workflow_run|secrets\./);
 for(const match of workflow.matchAll(/uses: ([^\s]+)@([^\s]+)/g))assert.match(match[2],/^[a-f0-9]{40}$/);
 assert.equal([...workflow.matchAll(/uses: actions\/checkout@/g)].length,[...workflow.matchAll(/persist-credentials: false/g)].length);
});
test('setup and CI consume the lock, and audit does not ignore advisories',()=>{
 assert.match(read('scripts/setup-macos.sh'),/uv sync --locked --extra pipeline --extra dev/);
 const workflow=read('.github/workflows/test.yml');
 assert.match(workflow,/uv lock --check/);
 assert.match(workflow,/uv sync --locked --extra dev/);
 assert.match(workflow,/python scripts\/audit_dependencies.py/);
 assert.doesNotMatch(read('scripts/audit_dependencies.py'),/--ignore-vuln|--exit-zero/);
});
