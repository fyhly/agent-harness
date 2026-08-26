import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, mkdir, writeFile, readFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { createConsoleServer } from '../server.mjs';

async function fixture() {
  const root = await mkdtemp(join(tmpdir(), 'harness-server-'));
  await mkdir(join(root, 'docs/system/domains'), { recursive: true });
  await mkdir(join(root, 'work/requirements'), { recursive: true });
  await mkdir(join(root, '.agents/workflows'), { recursive: true });
  await mkdir(join(root, '.agents/policies'), { recursive: true });
  await mkdir(join(root, '.agents/roles'), { recursive: true });
  await mkdir(join(root, '.agents/skills'), { recursive: true });
  await mkdir(join(root, '.agents/templates'), { recursive: true });
  await writeFile(join(root, 'docs/system/services.yaml'), 'schema_version: 1\nservices: {}\n');
  await writeFile(join(root, 'docs/system/environments.yaml'), 'schema_version: 1\nenvironments: []\n');
  await writeFile(join(root, '.agents/workflows/intake.md'), '# Intake\n');
  return root;
}

async function request(server, path) {
  const address = server.address();
  const res = await fetch(`http://127.0.0.1:${address.port}${path}`);
  return { status: res.status, json: res.headers.get('content-type')?.includes('application/json') ? await res.json() : null, text: await res.text().catch(() => '') };
}

test('server exposes state, requirements, catalog and safe document APIs', async (t) => {
  const root = await fixture();
  const server = createConsoleServer({ root, publicDir: join(process.cwd(), 'public') });
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  t.after(() => server.close());

  const state = await request(server, '/api/state');
  assert.equal(state.status, 200);
  assert.equal(state.json.projects, 0);

  const requirements = await request(server, '/api/requirements');
  assert.deepEqual(requirements.json, []);

  const catalog = await request(server, '/api/catalog');
  assert.equal(Array.isArray(catalog.json.system), true);

  const document = await request(server, '/api/document?path=.agents%2Fworkflows%2Fintake.md');
  assert.equal(document.json.content, '# Intake\n');

  const blocked = await request(server, '/api/document?path=..%2FAGENTS.md');
  assert.equal(blocked.status, 400);
});

test('UI shell contains only the five agreed primary navigation items', async () => {
  const html = await readFile(join(process.cwd(), 'public/index.html'), 'utf8');
  for (const label of ['概览', '项目', '需求', '流程与规范', '系统']) {
    assert.match(html, new RegExp(`data-nav="[^"]+"[^>]*>[^<]*${label}`));
  }
  assert.doesNotMatch(html, /data-nav="delivery"/);
  assert.doesNotMatch(html, /data-nav="release"/);
});
