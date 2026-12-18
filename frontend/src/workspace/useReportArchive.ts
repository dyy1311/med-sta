import { useEffect, useState } from "react";
import { fetchOlderReports, fetchReport } from "../api/client";
import type { ExecutionReport, ReportPage } from "../types";

/** 一次只保留选中的归档正文。快照替换、切表和清空都会使先前请求失效。 */
export function useReportArchive(
  sid: string, datasetId: string, initial: ReportPage | undefined, live: ExecutionReport[],
) {
  const [extended, setExtended] = useState<{ source: ReportPage; page: ReportPage }>();
  const [choice, setChoice] = useState<{ source?: ReportPage; latest: string; id: string }>();
  const [cursor, setCursor] = useState<{ source: ReportPage; before: string }>();
  const [pageError, setPageError] = useState<ReportPage>();
  const [attempt, setAttempt] = useState(0);
  const [loaded, setLoaded] = useState<{ source: ReportPage; id: string; report?: ExecutionReport }>();
  const page = extended && extended.source === initial ? extended.page : initial;
  const items = page?.items ?? [];
  const latest = live.at(-1)?.report_id ?? items.at(-1)?.report_id;
  const selected = choice && choice.source === initial && choice.latest === latest ? choice.id : latest;
  const selectedLive = live.find(r => r.report_id === selected);
  const id = selectedLive ? undefined : selected;
  const detail = loaded && loaded.source === initial && loaded.id === id ? loaded : undefined;

  // 轮次仅属于当前表。另一表翻页后，原表的扩展页可能已被替换。
  useEffect(() => {
    setChoice(undefined);
  }, [sid, datasetId]);

  useEffect(() => {
    if (!initial || !id) return;
    const controller = new AbortController();
    const { signal } = controller;
    fetchReport(sid, id, signal).then(report => {
      if (signal.aborted) return;
      if (report.report_id !== id || (report.dataset_id ?? "") !== datasetId) throw new Error("报告归属不一致");
      setLoaded({ source: initial, id, report: { ...report, archived: true } });
    }).catch(() => {
      if (!signal.aborted) setLoaded({ source: initial, id });
    });
    return () => controller.abort();
  }, [sid, datasetId, initial, id, attempt]);

  useEffect(() => {
    if (!initial || !page || cursor?.source !== initial) return;
    const controller = new AbortController();
    const { signal } = controller;
    fetchOlderReports(sid, datasetId, cursor.before, signal).then(older => {
      if (signal.aborted) return;
      setCursor(undefined);
      setExtended({ source: initial, page: {
        ...page, items: [...older.items, ...page.items], next_before: older.next_before,
      } });
    }).catch(() => {
      if (signal.aborted) return;
      setCursor(undefined);
      setPageError(initial);
    });
    return () => controller.abort();
  }, [sid, datasetId, initial, cursor, page]);

  const options = [
    ...items.map(item => ({ id: item.report_id, title: item.title })),
    ...live.map(r => ({ id: r.report_id, title: r.steps[0]?.title })),
  ];
  const total = (page?.total ?? 0) + live.length;
  return {
    options, total, selected, current: selectedLive ?? detail?.report,
    reports: detail?.report ? [detail.report, ...live] : live,
    loading: !!id && !detail, failed: !!detail && !detail.report,
    more: !!page?.next_before, paging: !!initial && cursor?.source === initial,
    pageError: !!initial && pageError === initial,
    choose: (value: string) => latest && setChoice({ source: initial, latest, id: value }),
    retry: () => { setLoaded(undefined); setAttempt(n => n + 1); },
    loadMore: () => {
      if (!initial || !page?.next_before) return;
      setPageError(undefined);
      setCursor({ source: initial, before: page.next_before });
    },
  };
}
