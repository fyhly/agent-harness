import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, mkdir, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { createConsoleServer } from '../server.mjs';

async function fixture() {
  const root = await mkdtemp(join(tmpdir(), 'harness-protocol-server-'));
  for (const group of ['workflows', 'policies', 'roles', 'skills', 'templates']) {
    await mkdir(join(root, `.agents/${group}`), { recursive: true });
  }
  await mkdir(join(root, 'docs/system'), { recursive: true });
  await mkdir(join(root, 'work/requirements'), { recursive: true });
  await writeFile(join(root, 'docs/system/services.yaml'), 'schema_version: 1\nservices: {}\n');
  await writeFile(join(root, '.agents/workflows/development.md'), '# Development\n\n遵守 [Safety](../policies/safety.md)。\n');
  await writeFile(join(root, '.agents/policies/safety.md'), '# Safety\n');
  await writeFile(join(root, '.agents/roles/developer.md'), '# Developer\n');
  await writeFile(join(root, '.agents/templates/issue.md'), '# Issue\n');
  await mkdir(join(root, '.agents/skills/sample'), { recursive: true });
  await writeFile(join(root, '.agents/skills/sample/SKILL.md'), '# Sample Skill\n');
  return root;
}

test('GET /api/protocol returns a graph derived only from current .agents markdown', async (t) => {
  const root = await fixture();
  const server = createConsoleServer({ root, publicDir: join(process.cwd(), 'public') });
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  t.after(() => server.close());
  const address = server.address();
  const response = await fetch(`http://127.0.0.1:${address.port}/api/protocol`);
  assert.equal(response.status, 200);
  const graph = await response.json();
  assert.equal(graph.nodes.length, 5);
  assert.equal(graph.edges.length, 1);
  assert.deepEqual(graph.edges[0], {
    source: '.agents/workflows/development.md',
    target: '.agents/policies/safety.md',
  });
});
