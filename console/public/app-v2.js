import { buildRequirementSummary, flattenIssues, milestoneSummary } from './requirement-model.js';

const requirementStyles = document.createElement('link');
requirementStyles.rel = 'stylesheet';
requirementStyles.href = '/requirements.css';
document.head.append(requirementStyles);

const state = {
  nav: 'overview',
  snapshot: null,
  projects: [],
  requirements: [],
  requirementDetails: new Map(),
  catalog: null,
  selectedRequirement: null,
  requirementTab: 'overview',
  requirementInspector: null,
  protocolGroup: 'workflows',
  systemGroup: 'system',
  documentPath: null,
};

const content = document.querySelector('#content');
const sectionTitle = document.querySelector('#sectionTitle');
const sectionSubtitle = document.querySelector('#sectionSubtitle');
const sectionEyebrow = document.querySelector('#sectionEyebrow');
const headerActions = document.querySelector('#headerActions');
const notice = document.querySelector('#notice');
const businessTitle = document.querySelector('#businessTitle');
const branchName = document.querySelector('#branchName');
const businessSelect = document.querySelector('#businessSelect');
const businessDialog = document.querySelector('#businessDialog');
const projectDialog = document.querySelector('#projectDialog');

function escapeHtml(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#039;');
}

function statusClass(status) {
  return String(status ?? 'UNKNOWN').toLowerCase().replaceAll(' ', '_');
}

function badge(status) {
  const value = status || 'UNKNOWN';
  return `<span class="badge ${statusClass(value)}">${escapeHtml(value)}</span>`;
}

function inlineMarkdown(value) {
  return value
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
}

function markdown(source) {
  const escaped = escapeHtml(source || '');
  const lines = escaped.split(/\r?\n/);
  let html = '';
  let inCode = false;
  let inList = false;
  for (const raw of lines) {
    const line = raw;
    if (line.startsWith('```')) {
      if (inList) { html += '</ul>'; inList = false; }
      html += inCode ? '</code></pre>' : '<pre><code>';
      inCode = !inCode;
      continue;
    }
    if (inCode) { html += `${line}\n`; continue; }
    const heading = line.match(/^(#{1,3})\s+(.+)$/);
    if (heading) {
      if (inList) { html += '</ul>'; inList = false; }
      const level = heading[1].length;
      html += `<h${level}>${inlineMarkdown(heading[2])}</h${level}>`;
      continue;
    }
    const item = line.match(/^\s*-\s+(.+)$/);
    if (item) {
      if (!inList) { html += '<ul>'; inList = true; }
      html += `<li>${inlineMarkdown(item[1])}</li>`;
      continue;
    }
    if (inList) { html += '</ul>'; inList = false; }
    if (/^\s*$/.test(line)) continue;
    html += `<p>${inlineMarkdown(line)}</p>`;
  }
  if (inList) html += '</ul>';
  if (inCode) html += '</code></pre>';
  return html;
}

async function api(path, options) {
  const response = await fetch(path, {
    headers: { 'content-type': 'application/json', ...(options?.headers || {}) },
    ...options,
  });
  const result = await response.json().catch(() => ({ status: 'FAIL', error: `HTTP ${response.status}` }));
  if (!response.ok) {
    const error = new Error(result.error || `HTTP ${response.status}`);
    error.status = result.status || 'FAIL';
    throw error;
  }
  return result;
}

function showNotice(message, type = 'pass') {
  notice.hidden = false;
  notice.className = `notice ${type === 'BLOCKED' ? 'blocked' : type === 'FAIL' ? 'fail' : ''}`;
  notice.textContent = message;
}

function clearNotice() {
  notice.hidden = true;
  notice.textContent = '';
  notice.className = 'notice';
}

async function hydrateRequirementDetails(requirements) {
  const pairs = await Promise.all(requirements.map(async (requirement) => {
    try {
      return [requirement.id, await api(`/api/requirements/${encodeURIComponent(requirement.id)}`)];
    } catch {
      return [requirement.id, null];
    }
  }));
  state.requirementDetails = new Map(pairs.filter(([, detail]) => detail));
}

async function refreshAll() {
  const [snapshot, projects, requirements, catalog] = await Promise.all([
    api('/api/state'),
    api('/api/projects'),
    api('/api/requirements'),
    api('/api/catalog'),
  ]);
  state.snapshot = snapshot;
  state.projects = projects;
  state.requirements = requirements;
  state.catalog = catalog;
  await hydrateRequirementDetails(requirements);
  if (state.selectedRequirement?.requirement?.id) {
    state.selectedRequirement = state.requirementDetails.get(state.selectedRequirement.requirement.id) || state.selectedRequirement;
  }
  renderBusinessContext();
  render();
}

function renderBusinessContext() {
  const snapshot = state.snapshot;
  businessTitle.textContent = snapshot?.businessId || '未创建业务';
  branchName.textContent = snapshot?.branch || 'UNKNOWN';
  const businesses = snapshot?.businesses || [];
  const current = snapshot?.businessId;
  businessSelect.innerHTML = '';
  if (businesses.length === 0) {
    businessSelect.add(new Option('暂无业务分支', ''));
    businessSelect.disabled = true;
  } else {
    for (const business of businesses) businessSelect.add(new Option(business.id, business.id, false, business.id === current));
    businessSelect.disabled = false;
  }
}

function setHeader(eyebrow, title, subtitle, actions = '') {
  sectionEyebrow.textContent = eyebrow;
  sectionTitle.textContent = title;
  sectionSubtitle.textContent = subtitle;
  headerActions.innerHTML = actions;
  bindHeaderActions();
}

function bindHeaderActions() {
  document.querySelector('#headerImportProject')?.addEventListener('click', () => projectDialog.showModal());
  document.querySelector('#headerCreateBusiness')?.addEventListener('click', () => businessDialog.showModal());
}

function render() {
  clearNotice();
  document.querySelectorAll('[data-nav]').forEach((button) => button.classList.toggle('active', button.dataset.nav === state.nav));
  if (state.nav === 'overview') renderOverview();
  if (state.nav === 'projects') renderProjects();
  if (state.nav === 'requirements') renderRequirements();
  if (state.nav === 'protocol') renderProtocol();
  if (state.nav === 'system') renderSystem();
}

function renderOverview() {
  const snapshot = state.snapshot;
  setHeader('业务工作台', '概览', '先创建业务，再导入项目；后续需求、流程与系统知识全部直接读取现有 Harness。', snapshot?.businessId ? '' : '<button id="headerCreateBusiness" class="primary-button" type="button">创建业务</button>');
  const businessReady = Boolean(snapshot?.businessId);
  const projectReady = snapshot?.projects > 0;
  content.innerHTML = `
    <div class="grid-4">
      <div class="metric"><div class="label">当前业务</div><div class="value compact-value">${escapeHtml(snapshot?.businessId || '—')}</div></div>
      <div class="metric"><div class="label">项目</div><div class="value">${snapshot?.projects ?? 0}</div></div>
      <div class="metric"><div class="label">需求</div><div class="value">${snapshot?.requirements ?? 0}</div></div>
      <div class="metric"><div class="label">Harness Branch</div><div class="value branch-value">${escapeHtml(snapshot?.branch || 'UNKNOWN')}</div></div>
    </div>
    <div class="card">
      <div class="eyebrow">初始化流程</div>
      <h2>业务 → 项目 → 需求</h2>
      <div class="steps">
        <div class="step ${businessReady ? 'done' : 'active'}"><span class="step-index">1</span><strong>创建业务</strong><span class="muted">建立 feature/&lt;business-id&gt; 业务分支</span></div>
        <div class="step ${projectReady ? 'done' : businessReady ? 'active' : ''}"><span class="step-index">2</span><strong>导入项目</strong><span class="muted">登记 Service、验证并同步 Repository</span></div>
        <div class="step ${projectReady ? 'active' : ''}"><span class="step-index">3</span><strong>进入研发</strong><span class="muted">需求直接展示现有 Requirement 产物链</span></div>
      </div>
    </div>
    ${!businessReady ? `<div class="empty"><h2>先创建业务</h2><p>Console 不创建第二套业务模型，业务直接对应 Harness 的 feature/&lt;business-id&gt; 分支。</p><button id="emptyCreateBusiness" class="primary-button" type="button">创建业务</button></div>` : !projectReady ? `<div class="empty"><h2>业务已就绪，下一步导入项目</h2><p>导入后会直接登记到现有 services.yaml；缺少 Deployment Runbook 时保持 BLOCKED。</p><button id="emptyImportProject" class="primary-button" type="button">导入项目</button></div>` : ''}
  `;
  document.querySelector('#emptyCreateBusiness')?.addEventListener('click', () => businessDialog.showModal());
  document.querySelector('#emptyImportProject')?.addEventListener('click', () => projectDialog.showModal());
}

function renderProjects() {
  setHeader('Repository Onboarding', '项目', '项目直接映射 docs/system/services.yaml 和 repos/<service>/，不维护额外项目注册表。', '<button id="headerImportProject" class="primary-button" type="button">导入项目</button>');
  if (state.projects.length === 0) {
    content.innerHTML = `<div class="empty"><h2>还没有项目</h2><p>创建业务后，从这里导入第一个 Git Repository。</p><button id="emptyImportProject" class="primary-button" type="button">导入项目</button></div>`;
    document.querySelector('#emptyImportProject')?.addEventListener('click', () => projectDialog.showModal());
    return;
  }
  content.innerHTML = `<div class="list">${state.projects.map((project) => `
    <article class="list-item">
      <div class="list-item-main">
        <div class="list-item-title">${escapeHtml(project.id)}</div>
        <div class="list-item-meta">${escapeHtml(project.repository)}</div>
        <div class="list-item-meta">本地 Repository：${project.local ? '已同步' : '未同步'} · Deployment Runbook：${project.runbook ? '已存在' : '缺失'}</div>
      </div>
      ${badge(project.onboarding)}
    </article>`).join('')}</div>`;
}

function artifactStrip(summary) {
  return `<div class="artifact-strip">${summary.artifacts.map((item) => `
    <div class="artifact-step ${item.present ? 'done' : ''}">
      <span class="artifact-dot"></span>
      <span>${escapeHtml(item.label)}</span>
    </div>`).join('')}</div>`;
}

function deliveryStrip(summary) {
  return `<div class="delivery-strip">${summary.deliveryStages.map((stage) => `
    <div class="delivery-stage ${statusClass(stage.state)}">
      <span class="delivery-marker"></span>
      <div><strong>${escapeHtml(stage.label)}</strong><span>${escapeHtml(stage.state)}</span></div>
    </div>`).join('')}</div>`;
}

function renderRequirements() {
  setHeader('Work / Requirements', '需求', '直接读取现有 Requirement 需求包，并按正式 Requirement Delivery 四步流程显示当前阶段。');
  if (state.selectedRequirement) {
    renderRequirementDetail(state.selectedRequirement);
    return;
  }
  if (state.requirements.length === 0) {
    content.innerHTML = `<div class="empty"><h2>暂无 Requirement</h2><p>Console 不预建 Requirement。现有 work/requirements 出现真实需求后会自动展示在这里。</p></div>`;
    return;
  }
  content.innerHTML = `<div class="requirement-list">${state.requirements.map((req) => {
    const detail = state.requirementDetails.get(req.id);
    const summary = detail ? buildRequirementSummary(detail) : null;
    return `
      <button class="requirement-card" type="button" data-requirement-id="${escapeHtml(req.id)}">
        <div class="requirement-card-head">
          <div>
            <div class="requirement-card-title">${escapeHtml(req.title || req.id)}</div>
            <div class="list-item-meta">${escapeHtml(req.id)}</div>
          </div>
          ${badge(req.status)}
        </div>
        ${summary ? `
          <div class="requirement-stage-row"><span class="muted">当前流程</span><strong>${escapeHtml(summary.currentStage)}</strong></div>
          ${deliveryStrip(summary)}
          <div class="requirement-card-foot">
            <span>里程碑 ${summary.milestones.done}/${summary.milestones.total}</span>
            <span>Issue ${summary.issues.done}/${summary.issues.total}</span>
            <span>Plan ${summary.plans.total}/${summary.issues.total}</span>
            ${summary.issues.blocked ? `<span class="danger-text">阻塞 ${summary.issues.blocked}</span>` : ''}
          </div>` : '<div class="muted">需求详情读取失败，点击查看原始记录。</div>'}
      </button>`;
  }).join('')}</div>`;
  document.querySelectorAll('[data-requirement-id]').forEach((button) => button.addEventListener('click', async () => {
    try {
      const cached = state.requirementDetails.get(button.dataset.requirementId);
      state.selectedRequirement = cached || await api(`/api/requirements/${encodeURIComponent(button.dataset.requirementId)}`);
      state.requirementTab = 'overview';
      state.requirementInspector = null;
      renderRequirements();
    } catch (error) { showNotice(error.message, error.status); }
  }));
}

function requirementTabs() {
  return [
    ['overview', '总览'],
    ['requirement', '需求文档'],
    ['solution', '设计方案'],
    ['milestones', '里程碑'],
    ['issues', 'Issues'],
    ['plans', 'Plans'],
    ['release', '发布'],
  ];
}

function renderRequirementDetail(detail) {
  const summary = buildRequirementSummary(detail);
  setHeader('Requirement', detail.requirement.title || detail.requirement.id, `${detail.requirement.id} · ${detail.requirement.status} · ${summary.currentStage}`, '<button id="backRequirements" class="secondary-button" type="button">← 返回需求列表</button>');
  const tabs = requirementTabs();
  content.innerHTML = `
    <div class="requirement-hero card">
      <div class="requirement-hero-head">
        <div><div class="eyebrow">Requirement Delivery</div><h2>${escapeHtml(summary.currentStage)}</h2></div>
        ${badge(detail.requirement.status)}
      </div>
      ${deliveryStrip(summary)}
    </div>
    <div class="tabs requirement-tabs">${tabs.map(([key, label]) => `<button type="button" class="tab ${state.requirementTab === key ? 'active' : ''}" data-requirement-tab="${key}">${label}</button>`).join('')}</div>
    <div id="requirementTabBody">${renderRequirementTab(detail, summary)}</div>`;

  document.querySelector('#backRequirements')?.addEventListener('click', () => {
    state.selectedRequirement = null;
    state.requirementInspector = null;
    state.requirementTab = 'overview';
    renderRequirements();
  });
  document.querySelectorAll('[data-requirement-tab]').forEach((button) => button.addEventListener('click', () => {
    state.requirementTab = button.dataset.requirementTab;
    state.requirementInspector = null;
    renderRequirements();
  }));
  bindRequirementDocs();
}

function renderRequirementTab(detail, summary) {
  if (state.requirementTab === 'requirement') return recordDocument(detail.requirement, '需求文档');
  if (state.requirementTab === 'solution') return detail.solution ? recordDocument(detail.solution, '设计方案') : missingArtifact('Solution', '总体方案形成时才创建 solution.md。');
  if (state.requirementTab === 'milestones') return renderMilestones(detail);
  if (state.requirementTab === 'issues') return renderIssues(detail);
  if (state.requirementTab === 'plans') return renderPlans(detail);
  if (state.requirementTab === 'release') return renderReleases(detail);
  return renderRequirementOverview(detail, summary);
}

function recordDocument(record, label) {
  return `<div class="card document-view"><div class="document-heading"><div><div class="eyebrow">${escapeHtml(label)}</div><h2>${escapeHtml(record.title || record.id)}</h2></div>${badge(record.status)}</div><div class="markdown">${markdown(record.content)}</div></div>`;
}

function missingArtifact(name, reason) {
  return `<div class="empty"><h2>${escapeHtml(name)} 尚未创建</h2><p>${escapeHtml(reason)} 缺失代表流程尚未推进到这里，Console 不创建占位文件。</p></div>`;
}

function renderRequirementOverview(detail, summary) {
  const issues = flattenIssues(detail);
  return `
    <div class="grid-4 requirement-metrics">
      <div class="metric"><div class="label">Milestones</div><div class="value">${summary.milestones.total}</div><div class="metric-note">${summary.milestones.done} DONE</div></div>
      <div class="metric"><div class="label">Issues</div><div class="value">${summary.issues.total}</div><div class="metric-note">${summary.issues.active} 执行中 · ${summary.issues.blocked} 阻塞</div></div>
      <div class="metric"><div class="label">Plans</div><div class="value">${summary.plans.total}</div><div class="metric-note">${summary.plans.ready} READY</div></div>
      <div class="metric"><div class="label">Release</div><div class="value">${summary.releases}</div><div class="metric-note">仅真实发布范围出现时创建</div></div>
    </div>
    <div class="card">
      <div class="eyebrow">需求包结构</div>
      <h2>Requirement → Solution → Milestone → Issue → Plan</h2>
      ${artifactStrip(summary)}
      ${summary.nextArtifact ? `<p class="muted">下一项尚未形成的正式产物：<strong>${escapeHtml(summary.nextArtifact)}</strong></p>` : '<p class="muted">需求包核心产物链已经形成；完成状态仍以各对象自己的正式状态与 Evidence 为准。</p>'}
    </div>
    <div class="split requirement-overview-split">
      <div class="card">
        <div class="eyebrow">需求地图</div>
        <div class="requirement-tree">
          ${treeNode(detail.requirement, 'Requirement')}
          <div class="tree-children">
            ${detail.solution ? treeNode(detail.solution, 'Solution') : '<div class="tree-node muted">Solution 尚未创建</div>'}
            ${(detail.milestones || []).map((milestone) => `<div class="tree-node"><button class="tree-link" data-req-doc="${escapeHtml(milestone.path)}">${escapeHtml(milestone.id)} · ${escapeHtml(milestone.title)}</button> ${badge(milestone.status)}<div class="tree-children">${(milestone.issues || []).map((issue) => issueTree(issue)).join('') || '<span class="muted">暂无 Issue</span>'}</div></div>`).join('')}
            ${(detail.unassignedIssues || []).length ? `<div class="tree-node warning-node"><strong>未解析到 Milestone 的 Issue</strong><div class="tree-children">${detail.unassignedIssues.map(issueTree).join('')}</div></div>` : ''}
          </div>
        </div>
      </div>
      <div>
        <div class="card">
          <div class="eyebrow">当前执行</div>
          <h2>${issues.length ? `${summary.issues.done}/${summary.issues.total} Issues DONE` : '尚无 Issue'}</h2>
          ${issues.length ? `<div class="issue-mini-list">${issues.map((issue) => `<div class="issue-mini"><div><strong>${escapeHtml(issue.id)}</strong><span>${escapeHtml(issue.title || '')}</span></div>${badge(issue.status)}</div>`).join('')}</div>` : '<p class="muted">Milestone 可执行范围明确后才创建 Issue。</p>'}
        </div>
        ${renderRequirementInspector()}
      </div>
    </div>`;
}

function treeNode(record, label) {
  return `<div class="tree-node current"><div class="eyebrow">${label}</div><button class="tree-link" data-req-doc="${escapeHtml(record.path)}">${escapeHtml(record.title || record.id)}</button> ${badge(record.status)}</div>`;
}

function issueTree(issue) {
  return `<div class="tree-node"><button class="tree-link" data-req-doc="${escapeHtml(issue.path)}">${escapeHtml(issue.id)} · ${escapeHtml(issue.title)}</button> ${badge(issue.status)}<div class="tree-children">${issue.plan ? `<div><button class="tree-link" data-req-doc="${escapeHtml(issue.plan.path)}">Plan · ${escapeHtml(issue.plan.id)}</button> ${badge(issue.plan.status)}</div>` : '<span class="muted">Plan 尚未创建</span>'}</div></div>`;
}

function renderMilestones(detail) {
  const milestones = detail.milestones || [];
  if (!milestones.length) return missingArtifact('Milestone', '需要组织已确认范围和依赖时才创建 Milestone。');
  return `<div class="milestone-grid">${milestones.map((milestone) => {
    const summary = milestoneSummary(milestone);
    return `<article class="card milestone-card">
      <div class="milestone-head"><div><div class="eyebrow">${escapeHtml(milestone.id)}</div><h2>${escapeHtml(milestone.title || milestone.id)}</h2></div>${badge(milestone.status)}</div>
      <div class="progress-row"><div class="progress-track"><span style="width:${summary.percent}%"></span></div><strong>${summary.percent}%</strong></div>
      <div class="milestone-stats"><span>${summary.done}/${summary.total} DONE</span><span>${summary.active} 执行中</span><span>${summary.blocked} 阻塞</span></div>
      <div class="issue-mini-list">${(milestone.issues || []).map((issue) => `<div class="issue-mini"><div><strong>${escapeHtml(issue.id)}</strong><span>${escapeHtml(issue.title || '')}</span></div>${badge(issue.status)}</div>`).join('') || '<span class="muted">暂无 Issue</span>'}</div>
      <button type="button" class="ghost-button inline-action" data-req-doc="${escapeHtml(milestone.path)}">查看 Milestone 原文</button>
    </article>`;
  }).join('')}</div>${renderRequirementInspector()}`;
}

function issueRole(issue, key) {
  return issue.metadata?.[key] || 'UNKNOWN';
}

function renderIssues(detail) {
  const issues = flattenIssues(detail);
  if (!issues.length) return missingArtifact('Issue', 'Milestone 可执行范围明确后才创建 Issue。');
  return `<div class="issue-board">${issues.map((issue) => `
    <article class="card issue-card">
      <div class="issue-card-head"><div><div class="eyebrow">${escapeHtml(issue.id)}</div><h2>${escapeHtml(issue.title || issue.id)}</h2></div>${badge(issue.status)}</div>
      <div class="key-value-grid">
        <div><span>Milestone</span><strong>${escapeHtml(issue.metadata?.Milestone || 'UNKNOWN')}</strong></div>
        <div><span>Target</span><strong>${escapeHtml(issue.metadata?.['Target 类型'] || 'UNKNOWN')}</strong></div>
        <div><span>Developer</span><strong>${escapeHtml(issueRole(issue, 'Developer Owner'))}</strong></div>
        <div><span>Reviewer</span><strong>${escapeHtml(issueRole(issue, 'Independent Reviewer'))}</strong></div>
      </div>
      <div class="issue-plan-line"><span>Plan</span>${issue.plan ? badge(issue.plan.status) : '<span class="badge unknown">PENDING</span>'}</div>
      <button type="button" class="ghost-button inline-action" data-req-doc="${escapeHtml(issue.path)}">查看 Issue 原文</button>
    </article>`).join('')}</div>${renderRequirementInspector()}`;
}

function renderPlans(detail) {
  const issues = flattenIssues(detail);
  if (!issues.length) return missingArtifact('Plan', 'Plan 只属于真实 Issue，且复用对应 Issue ID。');
  return `<div class="plan-list">${issues.map((issue) => issue.plan ? `
    <article class="card plan-card">
      <div><div class="eyebrow">${escapeHtml(issue.id)}</div><h2>${escapeHtml(issue.plan.title || issue.title || issue.id)}</h2><p class="muted">对应 Issue：${escapeHtml(issue.title || issue.id)}</p></div>
      <div class="plan-actions">${badge(issue.plan.status)}<button type="button" class="ghost-button" data-req-doc="${escapeHtml(issue.plan.path)}">查看 Plan</button></div>
    </article>` : `
    <article class="card plan-card missing-plan">
      <div><div class="eyebrow">${escapeHtml(issue.id)}</div><h2>${escapeHtml(issue.title || issue.id)}</h2><p class="muted">Development 开始前才需要形成同名 Plan。</p></div>
      <span class="badge unknown">PLAN PENDING</span>
    </article>`).join('')}</div>${renderRequirementInspector()}`;
}

function renderReleases(detail) {
  const releases = detail.releases || [];
  if (!releases.length) return missingArtifact('Release', '只有存在真实发布范围并进入发布流程时才创建 Release 记录。');
  return `<div class="list">${releases.map((release) => `<article class="list-item"><div class="list-item-main"><div class="list-item-title">${escapeHtml(release.title || release.id)}</div><div class="list-item-meta">${escapeHtml(release.id)} · ${escapeHtml(release.path)}</div></div><div class="row-actions">${badge(release.status)}<button type="button" class="ghost-button" data-req-doc="${escapeHtml(release.path)}">查看</button></div></article>`).join('')}</div>${renderRequirementInspector()}`;
}

function renderRequirementInspector() {
  if (!state.requirementInspector) return '<div id="requirementInspector"></div>';
  return `<div id="requirementInspector" class="card document-view requirement-inspector"><div class="document-heading"><div><div class="eyebrow">原始 Source of Truth</div><h2>${escapeHtml(state.requirementInspector.path)}</h2></div><button type="button" class="icon-button" data-close-requirement-inspector aria-label="关闭">×</button></div><div class="markdown">${markdown(state.requirementInspector.content)}</div></div>`;
}

function bindRequirementDocs() {
  document.querySelectorAll('[data-req-doc]').forEach((button) => button.addEventListener('click', async () => {
    try {
      const doc = await api(`/api/document?path=${encodeURIComponent(button.dataset.reqDoc)}`);
      state.requirementInspector = doc;
      renderRequirements();
      requestAnimationFrame(() => document.querySelector('#requirementInspector')?.scrollIntoView({ behavior: 'smooth', block: 'start' }));
    } catch (error) { showNotice(error.message, error.status); }
  }));
  document.querySelector('[data-close-requirement-inspector]')?.addEventListener('click', () => {
    state.requirementInspector = null;
    renderRequirements();
  });
}

async function loadDocumentInto(path, selector) {
  try {
    const doc = await api(`/api/document?path=${encodeURIComponent(path)}`);
    const target = document.querySelector(selector);
    target.innerHTML = `<div class="eyebrow">${escapeHtml(path)}</div><div class="markdown">${markdown(doc.content)}</div>`;
  } catch (error) { showNotice(error.message, error.status); }
}

function renderProtocol() {
  setHeader('.agents/', '流程与规范', 'Workflow、Policy、Role、Skill、Template 直接读取现有 .agents/，Console 只做可视化。');
  const groups = [
    ['workflows', '工作流'], ['policies', '规范'], ['roles', '角色'], ['skills', '技能'], ['templates', '模板'],
  ];
  const items = state.catalog?.protocol?.[state.protocolGroup] || [];
  content.innerHTML = `
    <div class="tabs">${groups.map(([key, label]) => `<button type="button" class="tab ${state.protocolGroup === key ? 'active' : ''}" data-protocol-group="${key}">${label}</button>`).join('')}</div>
    <div class="split">
      <div class="document-list">${items.length ? items.map((item) => `<button class="document-button ${state.documentPath === item.path ? 'active' : ''}" type="button" data-catalog-doc="${escapeHtml(item.path)}">${escapeHtml(item.path.replace(`.agents/${state.protocolGroup}/`, ''))}</button>`).join('') : '<div class="empty"><p>暂无文档</p></div>'}</div>
      <div class="card document-view" id="catalogDocument"><div class="empty"><h2>选择一个文档</h2><p>右侧展示原始 Markdown 内容，Source of Truth 仍然是仓库文件。</p></div></div>
    </div>`;
  document.querySelectorAll('[data-protocol-group]').forEach((button) => button.addEventListener('click', () => { state.protocolGroup = button.dataset.protocolGroup; state.documentPath = null; renderProtocol(); }));
  bindCatalogDocs();
}

function systemCategory(path) {
  if (path.startsWith('docs/system/')) return 'system';
  if (path.startsWith('docs/architecture/')) return 'architecture';
  if (path.startsWith('docs/design/')) return 'design';
  if (path.startsWith('docs/rfcs/')) return 'rfcs';
  if (path.startsWith('docs/adr/')) return 'adr';
  if (path.startsWith('docs/testing/')) return 'testing';
  if (path.startsWith('docs/runbooks/')) return 'runbooks';
  if (path.startsWith('docs/postmortems/')) return 'postmortems';
  return 'other';
}

function renderSystem() {
  setHeader('docs/', '系统', '展示长期系统知识；服务依赖不进入 Console。');
  const groups = [
    ['system', '系统知识'], ['architecture', '架构'], ['design', '详细设计'], ['rfcs', 'RFC'], ['adr', 'ADR'], ['testing', '测试'], ['runbooks', 'Runbooks'], ['postmortems', 'Postmortems'],
  ];
  const items = (state.catalog?.system || []).filter((item) => systemCategory(item.path) === state.systemGroup);
  content.innerHTML = `
    <div class="tabs">${groups.map(([key, label]) => `<button type="button" class="tab ${state.systemGroup === key ? 'active' : ''}" data-system-group="${key}">${label}</button>`).join('')}</div>
    <div class="split">
      <div class="document-list">${items.length ? items.map((item) => `<button class="document-button" type="button" data-catalog-doc="${escapeHtml(item.path)}">${escapeHtml(item.path)}</button>`).join('') : '<div class="empty"><p>当前目录暂无已确认内容。</p></div>'}</div>
      <div class="card document-view" id="catalogDocument"><div class="empty"><h2>选择系统文档</h2><p>Console 不展示 docs/system/dependencies.yaml。</p></div></div>
    </div>`;
  document.querySelectorAll('[data-system-group]').forEach((button) => button.addEventListener('click', () => { state.systemGroup = button.dataset.systemGroup; state.documentPath = null; renderSystem(); }));
  bindCatalogDocs();
}

function bindCatalogDocs() {
  document.querySelectorAll('[data-catalog-doc]').forEach((button) => button.addEventListener('click', async () => {
    state.documentPath = button.dataset.catalogDoc;
    document.querySelectorAll('[data-catalog-doc]').forEach((item) => item.classList.toggle('active', item.dataset.catalogDoc === state.documentPath));
    await loadDocumentInto(state.documentPath, '#catalogDocument');
  }));
}

document.querySelectorAll('[data-nav]').forEach((button) => button.addEventListener('click', () => {
  state.nav = button.dataset.nav;
  state.selectedRequirement = null;
  state.requirementInspector = null;
  state.requirementTab = 'overview';
  state.documentPath = null;
  render();
}));

document.querySelector('#openBusinessDialog').addEventListener('click', () => businessDialog.showModal());
document.querySelectorAll('[data-close-dialog]').forEach((button) => button.addEventListener('click', () => document.querySelector(`#${button.dataset.closeDialog}`).close()));

businessSelect.addEventListener('change', async () => {
  if (!businessSelect.value || businessSelect.value === state.snapshot?.businessId) return;
  try {
    showNotice(`正在切换到 ${businessSelect.value}…`);
    await api('/api/businesses', { method: 'POST', body: JSON.stringify({ businessId: businessSelect.value }) });
    await refreshAll();
  } catch (error) { showNotice(error.message, error.status); renderBusinessContext(); }
});

document.querySelector('#businessForm').addEventListener('submit', async (event) => {
  event.preventDefault();
  const data = new FormData(event.currentTarget);
  try {
    const result = await api('/api/businesses', { method: 'POST', body: JSON.stringify({ businessId: data.get('businessId') }) });
    businessDialog.close();
    showNotice(`${result.branch} 已就绪`);
    event.currentTarget.reset();
    await refreshAll();
  } catch (error) { showNotice(error.message, error.status); }
});

document.querySelector('#projectForm').addEventListener('submit', async (event) => {
  event.preventDefault();
  const data = new FormData(event.currentTarget);
  try {
    const result = await api('/api/projects', { method: 'POST', body: JSON.stringify({ serviceId: data.get('serviceId'), repository: data.get('repository') }) });
    projectDialog.close();
    showNotice(result.summary, result.status);
    event.currentTarget.reset();
    await refreshAll();
  } catch (error) { showNotice(error.message, error.status); }
});

refreshAll().catch((error) => {
  content.innerHTML = `<div class="empty"><h2>Console 启动失败</h2><p>${escapeHtml(error.message)}</p></div>`;
  showNotice(error.message, 'FAIL');
});
