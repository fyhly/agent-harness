import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, mkdir, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import {
  readServices,
  readRequirements,
  readRequirementDetail,
  listCatalog,
  resolveReadableDocument,
} from '../lib/harness.mjs';

async function fixture() {
  const root = await mkdtemp(join(tmpdir(), 'harness-console-'));
  await mkdir(join(root, 'docs/system/domains'), { recursive: true });
  await mkdir(join(root, 'docs/architecture'), { recursive: true });
  await mkdir(join(root, '.agents/workflows'), { recursive: true });
  await mkdir(join(root, '.agents/policies'), { recursive: true });
  await mkdir(join(root, '.agents/roles'), { recursive: true });
  await mkdir(join(root, '.agents/skills/sample'), { recursive: true });
  await mkdir(join(root, '.agents/templates'), { recursive: true });
  await mkdir(join(root, 'work/requirements/REQ-20260826-console/milestones/MS-20260826-v1'), { recursive: true });
  await mkdir(join(root, 'work/requirements/REQ-20260826-console/issues'), { recursive: true });
  await mkdir(join(root, 'work/requirements/REQ-20260826-console/plans'), { recursive: true });

  await writeFile(join(root, 'docs/system/services.yaml'), 'schema_version: 1\nservices:\n  api: "https://example.com/api.git"\n');
  await writeFile(join(root, 'docs/system/dependencies.yaml'), 'schema_version: 1\ndependencies: []\n');
  await writeFile(join(root, 'docs/system/environments.yaml'), 'schema_version: 1\nenvironments: []\n');
  await writeFile(join(root, 'docs/system/domains/trading.md'), '# Trading\n');
  await writeFile(join(root, 'docs/architecture/overview.md'), '# Architecture\n');
  await writeFile(join(root, '.agents/workflows/intake.md'), '# Intake\n');
  await writeFile(join(root, '.agents/policies/safety.md'), '# Safety\n');
  await writeFile(join(root, '.agents/roles/developer.md'), '# Developer\n');
  await writeFile(join(root, '.agents/skills/sample/SKILL.md'), '# Sample skill\n');
  await writeFile(join(root, '.agents/templates/requirement.md'), '# Requirement template\n');

  const req = join(root, 'work/requirements/REQ-20260826-console');
  await writeFile(join(req, 'requirement.md'), '# Requirement：Console\n\n## 元数据\n\n- ID：`REQ-20260826-console`\n- 状态：`IN_PROGRESS`\n- Owner：`main-agent`\n');
  await writeFile(join(req, 'solution.md'), '# Solution：Console\n\n## 元数据\n\n- 状态：`CONFIRMED`\n');
  await writeFile(join(req, 'milestones/MS-20260826-v1/README.md'), '# Milestone：V1\n\n## 元数据\n\n- ID：`MS-20260826-v1`\n- 状态：`IN_PROGRESS`\n');
  await writeFile(join(req, 'issues/ISSUE-20260826-ui.md'), '# Issue：UI\n\n## 元数据\n\n- ID：`ISSUE-20260826-ui`\n- Milestone：`../milestones/MS-20260826-v1/README.md`\n- 状态：`IN_PROGRESS`\n');
  await writeFile(join(req, 'plans/ISSUE-20260826-ui.md'), '# Plan：UI\n\n## 元数据\n\n- ID：`ISSUE-20260826-ui`\n- 状态：`READY`\n');
  return root;
}

test('readServices parses the existing simple service registry', async () => {
  const root = await fixture();
  assert.deepEqual(await readServices(root), [{ id: 'api', repository: 'https://example.com/api.git' }]);
});

test('readRequirements reads authority status from requirement markdown', async () => {
  const root = await fixture();
  const items = await readRequirements(root);
  assert.equal(items.length, 1);
  assert.equal(items[0].id, 'REQ-20260826-console');
  assert.equal(items[0].title, 'Console');
  assert.equal(items[0].status, 'IN_PROGRESS');
});

test('readRequirementDetail maps Requirement -> Solution -> Milestone -> Issue -> Plan without moving files', async () => {
  const root = await fixture();
  const detail = await readRequirementDetail(root, 'REQ-20260826-console');
  assert.equal(detail.requirement.status, 'IN_PROGRESS');
  assert.equal(detail.solution.status, 'CONFIRMED');
  assert.equal(detail.milestones[0].id, 'MS-20260826-v1');
  assert.equal(detail.milestones[0].issues[0].id, 'ISSUE-20260826-ui');
  assert.equal(detail.milestones[0].issues[0].plan.status, 'READY');
});

test('system catalog excludes dependencies while protocol exposes the five existing groups', async () => {
  const root = await fixture();
  const catalog = await listCatalog(root);
  assert.deepEqual(Object.keys(catalog.protocol), ['workflows', 'policies', 'roles', 'skills', 'templates']);
  assert.equal(catalog.system.some((item) => item.path.includes('dependencies.yaml')), false);
  assert.equal(catalog.system.some((item) => item.path.includes('environments.yaml')), true);
});

test('document resolver allows only existing .agents/docs/work files and blocks traversal', async () => {
  const root = await fixture();
  assert.equal((await resolveReadableDocument(root, '.agents/workflows/intake.md')).endsWith('intake.md'), true);
  await assert.rejects(() => resolveReadableDocument(root, '../AGENTS.md'));
  await assert.rejects(() => resolveReadableDocument(root, 'repos/api/.git/config'));
});
