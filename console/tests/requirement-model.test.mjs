import test from 'node:test';
import assert from 'node:assert/strict';
import {
  buildRequirementSummary,
  flattenIssues,
  milestoneSummary,
} from '../public/requirement-model.js';

function fixture() {
  return {
    requirement: { id: 'REQ-20260826-demo', status: 'IN_PROGRESS' },
    solution: { status: 'CONFIRMED' },
    milestones: [
      {
        id: 'MS-20260826-core',
        status: 'IN_PROGRESS',
        issues: [
          { id: 'ISSUE-1', status: 'DONE', plan: { status: 'READY' } },
          { id: 'ISSUE-2', status: 'IN_PROGRESS', plan: { status: 'READY' } },
        ],
      },
      {
        id: 'MS-20260826-ui',
        status: 'READY',
        issues: [
          { id: 'ISSUE-3', status: 'BLOCKED', plan: null },
        ],
      },
    ],
    unassignedIssues: [
      { id: 'ISSUE-4', status: 'READY', plan: { status: 'DRAFT' } },
    ],
    releases: [{ id: 'REL-1', status: 'DRAFT' }],
  };
}

test('flattenIssues returns every issue once', () => {
  const items = flattenIssues(fixture());
  assert.deepEqual(items.map((item) => item.id), ['ISSUE-1', 'ISSUE-2', 'ISSUE-3', 'ISSUE-4']);
});

test('buildRequirementSummary derives artifact and execution counts from existing records', () => {
  const summary = buildRequirementSummary(fixture());
  assert.equal(summary.milestones.total, 2);
  assert.equal(summary.milestones.done, 0);
  assert.equal(summary.issues.total, 4);
  assert.equal(summary.issues.done, 1);
  assert.equal(summary.issues.active, 1);
  assert.equal(summary.issues.blocked, 1);
  assert.equal(summary.plans.total, 3);
  assert.equal(summary.plans.ready, 2);
  assert.equal(summary.releases, 1);
  assert.equal(summary.nextArtifact, 'Plan');
});

test('buildRequirementSummary reports complete artifact chain when every issue has a plan', () => {
  const detail = fixture();
  detail.milestones[1].issues[0].plan = { status: 'READY' };
  const summary = buildRequirementSummary(detail);
  assert.equal(summary.nextArtifact, null);
  assert.deepEqual(summary.artifacts.map((item) => [item.key, item.present]), [
    ['requirement', true],
    ['solution', true],
    ['milestones', true],
    ['issues', true],
    ['plans', true],
  ]);
});

test('milestoneSummary computes issue completion and blockers', () => {
  const summary = milestoneSummary(fixture().milestones[0]);
  assert.deepEqual(summary, { total: 2, done: 1, active: 1, blocked: 0, percent: 50 });
});

test('milestoneSummary handles an empty milestone without NaN', () => {
  const summary = milestoneSummary({ issues: [] });
  assert.deepEqual(summary, { total: 0, done: 0, active: 0, blocked: 0, percent: 0 });
});

test('buildRequirementSummary maps the existing four-step Requirement Delivery workflow', () => {
  const detail = fixture();
  detail.solution.metadata = { 'Gate 结果': 'CONFIRMED' };
  detail.milestones[1].issues[0].plan = { status: 'READY' };
  const summary = buildRequirementSummary(detail);
  assert.equal(summary.currentStage, 'Implementation Delivery');
  assert.deepEqual(summary.deliveryStages.map((stage) => [stage.label, stage.state]), [
    ['创建需求包', 'DONE'],
    ['人工确认', 'DONE'],
    ['实施交付', 'ACTIVE'],
    ['完成 Requirement', 'WAITING'],
  ]);
});

test('buildRequirementSummary advances to completion when all issues are done', () => {
  const detail = fixture();
  detail.solution.metadata = { 'Gate 结果': 'CONFIRMED' };
  for (const milestone of detail.milestones) {
    for (const issue of milestone.issues) {
      issue.status = 'DONE';
      issue.plan ||= { status: 'READY' };
    }
  }
  detail.unassignedIssues[0].status = 'DONE';
  const summary = buildRequirementSummary(detail);
  assert.equal(summary.currentStage, '完成 Requirement');
  assert.equal(summary.deliveryStages[2].state, 'DONE');
  assert.equal(summary.deliveryStages[3].state, 'ACTIVE');
});
