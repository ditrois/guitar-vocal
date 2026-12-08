import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const source=readFileSync(new URL('../workflows/test.yml',import.meta.url),'utf8');
test('OVH Python 3.11 uses a private venv with python and pip before installing app dependencies',()=>{
 const setup=source.indexOf('python3 -m venv "$RUNNER_TEMP/guitar-vocal-python"');
 const path=source.indexOf('echo "$RUNNER_TEMP/guitar-vocal-python/bin" >> "$GITHUB_PATH"');
 const install=source.indexOf("python -m pip install -e '.[dev]'");
 assert.ok(setup>0&&path>setup&&install>path);
 assert.match(source,/python3 -c 'import sys; assert sys.version_info\[:2\] == \(3, 11\)'/);
 assert.match(source,/guitar-vocal-python\/bin\/python" -m pip --version/);
 assert.match(source,/pytest -m 'not e2e'/);
 assert.doesNotMatch(source,/--break-system-packages|sudo pip/);
});
