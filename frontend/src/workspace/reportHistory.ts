import type { ExecutionReport, WorkspaceSnapshot, WorkspaceTab } from "../types";

export function upsertReport(reports: ExecutionReport[], report: ExecutionReport, updated = false) {
  if (!report.report_id) return [...(updated ? reports.slice(0, -1) : reports), report];
  const same = reports.find(item => item.report_id === report.report_id);
  const seq = report.eventSeq;
  if (seq != null && same?.eventSeq != null && seq <= same.eventSeq) return reports;

  // 快照后的事件也可能乱序。迟到的旧轮仍可见，不能抢占最新轮的导出入口。
  const next = reports.filter(item => item !== same);
  const index = seq == null ? -1 : next.findIndex(item => item.eventSeq != null && item.eventSeq > seq);
  next.splice(index < 0 ? next.length : index, 0, report);
  return next;
}

export function clearReports(tabs: WorkspaceTab[], sid: string, seq?: number | null) {
  return tabs.map(tab => {
    if (tab.sessionId !== sid || (seq != null && (tab.reportSeq ?? -1) >= seq)) return tab;
    // HTTP 清空响应有可能晚于下一轮 WebSocket 事件。
    const reports = seq == null ? [] : tab.reports.filter(r => (r.eventSeq ?? -1) > seq);
    return { ...tab, reports, historyPage: undefined, unknownPage: undefined, reportSeq: seq ?? tab.reportSeq };
  });
}

/** 仅修改 hydrate 生成的标签副本。全量快照只覆盖读取开始时已有的事件。 */
export function restoreReports(
  tabs: WorkspaceTab[], snapshot: WorkspaceSnapshot, pending: ExecutionReport[], clearedAt: number,
) {
  const { report, previous_reports: history, profile_seq: seq } = snapshot;
  const targetId = report?.dataset_id ?? snapshot.active_dataset_id ?? snapshot.datasets[0]?.dataset_id;
  const target = tabs.find(tab => tab.datasetId === targetId);
  if (!history || seq == null) {
    if (clearedAt > 0 && !report) {
      for (const tab of tabs) tab.reports = [];
    } else if (target) {
      for (const item of pending) target.reports = upsertReport(target.reports, item);
      if (report) target.reports = upsertReport(target.reports, report);
    }
    return;
  }

  const byDataset = new Map(tabs.map(tab => [tab.datasetId, tab]));
  const live = new Map<WorkspaceTab, ExecutionReport[]>();
  for (const tab of tabs) {
    if ((tab.reportSeq ?? -1) > seq) continue;
    live.set(tab, tab.reports.filter(item => (item.eventSeq ?? -1) > seq));
    tab.reportSeq = seq;
    tab.historyPage = seq >= clearedAt ? snapshot.report_pages?.[tab.datasetId] : undefined;
    tab.unknownPage = seq >= clearedAt ? snapshot.report_pages?.[""] : undefined;
    tab.reports = [];
  }
  if (seq >= clearedAt) {
    for (const item of history) {
      const tab = item.dataset_id ? byDataset.get(item.dataset_id) : target;
      if (tab && live.has(tab)) tab.reports.push({ ...item, archived: true });
    }
    if (report && target && live.has(target)) target.reports.push({ ...report, eventSeq: seq });
  }
  for (const [tab, events] of live) {
    for (const item of events) tab.reports = upsertReport(tab.reports, item);
  }
  if (target) {
    for (const item of pending) {
      if ((item.eventSeq ?? -1) > Math.max(seq, clearedAt)) target.reports = upsertReport(target.reports, item);
    }
  }
}
