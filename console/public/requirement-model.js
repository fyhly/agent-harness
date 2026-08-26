if (typeof document !== 'undefined') {
  void import('./protocol-v3.js').catch((error) => console.error('Protocol visualization failed to load', error));
}

const ACTIVE_ISSUE_STATUSES = new Set(['IN_PROGRESS', 'LOCAL_READY', 'READY_TO_MERGE']);

export function flattenIssues(detail) {
  const seen = new Set();
  const result = [];
  const candidates = [
    ...(detail?.milestones || []).flatMap((milestone) => milestone?.issues || []),
    ...(detail?.unassignedIssues || []),
  ];
  for (const issue of candidates) {
    if (!issue?.id || seen.has(issue.id)) continue;
    seen.add(issue.id);
    result.push(issue);
  }
  return result;
}

function countStatuses(items, predicate) {
  return items.reduce((count, item) => count + (predicate(item) ? 1 : 0), 0);
}

export function milestoneSummary(milestone) {
  const issues = milestone?.issues || [];
  const total = issues.length;
  const done = countStatuses(issues, (issue) => issue.status === 'DONE');
  const active = countStatuses(issues, (issue) => ACTIVE_ISSUE_STATUSES.has(issue.status));
  const blocked = countStatuses(issues, (issue) => issue.status === 'BLOCKED');
  return {
    total,
    done,
    active,
    blocked,
    percent: total === 0 ? 0 : Math.round((done / total) * 100),
  };
}

export function buildRequirementSummary(detail) {
  const milestones = detail?.milestones || [];
  const issues = flattenIssues(detail);
  const plans = issues.map((issue) => issue.plan).filter(Boolean);
  const artifacts = [
    { key: 'requirement', label: '需求文档', present: Boolean(detail?.requirement) },
    { key: 'solution', label: '设计方案', present: Boolean(detail?.solution) },
    { key: 'milestones', label: '里程碑', present: milestones.length > 0 },
    { key: 'issues', label: 'Issue', present: issues.length > 0 },
    { key: 'plans', label: 'Plan', present: issues.length > 0 && plans.length === issues.length },
  ];
  const firstMissing = artifacts.find((item) => !item.present);
  const packageReady = artifacts.every((item) => item.present);
  const confirmation = detail?.solution?.metadata?.['Gate 结果'] === 'CONFIRMED';
  const implementationDone = issues.length > 0 && issues.every((issue) => issue.status === 'DONE');
  const requirementDone = detail?.requirement?.status === 'DONE';
  let currentStage = '创建需求包';
  if (packageReady && !confirmation) currentStage = '等待人工确认';
  if (packageReady && confirmation) currentStage = implementationDone ? '完成 Requirement' : 'Implementation Delivery';
  if (requirementDone) currentStage = 'DONE';
  const remainingIssues = issues.filter((issue) => issue.status !== 'DONE');
  const implementationState = implementationDone
    ? 'DONE'
    : packageReady && confirmation
      ? (remainingIssues.length > 0 && remainingIssues.every((issue) => issue.status === 'BLOCKED') ? 'BLOCKED' : 'ACTIVE')
      : 'WAITING';
  const deliveryStages = [
    { key: 'package', label: '创建需求包', state: packageReady ? 'DONE' : 'ACTIVE' },
    { key: 'confirmation', label: '人工确认', state: confirmation ? 'DONE' : packageReady ? 'ACTIVE' : 'WAITING' },
    { key: 'implementation', label: '实施交付', state: implementationState },
    { key: 'completion', label: '完成 Requirement', state: requirementDone ? 'DONE' : implementationDone ? 'ACTIVE' : 'WAITING' },
  ];
  return {
    artifacts,
    deliveryStages,
    currentStage,
    nextArtifact: firstMissing ? ({
      requirement: 'Requirement',
      solution: 'Solution',
      milestones: 'Milestone',
      issues: 'Issue',
      plans: 'Plan',
    })[firstMissing.key] : null,
    milestones: {
      total: milestones.length,
      done: countStatuses(milestones, (item) => item.status === 'DONE'),
      active: countStatuses(milestones, (item) => item.status === 'IN_PROGRESS'),
      blocked: countStatuses(milestones, (item) => item.status === 'BLOCKED'),
    },
    issues: {
      total: issues.length,
      done: countStatuses(issues, (item) => item.status === 'DONE'),
      active: countStatuses(issues, (item) => ACTIVE_ISSUE_STATUSES.has(item.status)),
      blocked: countStatuses(issues, (item) => item.status === 'BLOCKED'),
      ready: countStatuses(issues, (item) => item.status === 'READY'),
    },
    plans: {
      total: plans.length,
      ready: countStatuses(plans, (item) => item.status === 'READY'),
      blocked: countStatuses(plans, (item) => item.status === 'BLOCKED'),
      draft: countStatuses(plans, (item) => item.status === 'DRAFT'),
    },
    releases: (detail?.releases || []).length,
  };
}
