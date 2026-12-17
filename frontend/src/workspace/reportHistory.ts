import type { ExecutionReport, WorkspaceSnapshot, WorkspaceTab } from "../types";

export function upsertReport(reports: ExecutionReport[], report: ExecutionReport, updated = false) {
  if (report.report_id) {
    // 旧服务端只返回末轮，按回放顺序将同编号的最终版本移至末尾。
    return [...reports.filter(item => item.report_id !== report.report_id), report];
  }
  return [...(updated ? reports.slice(0, -1) : reports), report];
}

export function clearReports(tabs: WorkspaceTab[], sid: string, seq?: number | null) {
  return tabs.map(tab => {
    if (tab.sessionId !== sid || (seq != null && (tab.reportSeq ?? -1) >= seq)) return tab;
    // HTTP 清空响应有可能晚于下一轮 WebSocket 事件。
    const reports = seq == null ? [] : tab.reports.filter(r => (r.eventSeq ?? -1) > seq);
    return { ...tab, reports, reportSeq: seq ?? tab.reportSeq };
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
