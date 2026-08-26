import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { join } from 'node:path';

test('protocol visualization is loaded as an isolated console plugin and exposes three modes', async () => {
  const model = await readFile(join(process.cwd(), 'public/requirement-model.js'), 'utf8');
  assert.match(model, /protocol-v3\.js/);
  const source = await readFile(join(process.cwd(), 'public/protocol-v3.js'), 'utf8');
  assert.match(source, /\/api\/protocol/);
  assert.match(source, /工作流视图/);
  assert.match(source, /关系视图/);
  assert.match(source, /文档视图/);
  assert.match(source, /data-protocol-v3-mode/);
});
