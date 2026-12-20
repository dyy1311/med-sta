import { act, fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import { FakeWebSocket, installFakeWebSocket, jsonResponse, mockFetch, PROFILE, REPORT } from "./test/mocks";

/**
 * 刷新后「工作区 ↔ 会话区」同源：
 * 快照接口补齐右栏，事件流只做增量；工作区按会话过滤，切会话不得串台。
 */

const REPORT_WITH_ID = { ...REPORT, report_id: "r1" };

interface SessionItem {
  session_id: string;
  dataset_id: string | null;
  name: string;
  status: string;
}

function snapshotOf(sessionId: string, datasetId: string | null, name: string, report: unknown) {
  return {
    session_id: sessionId,
    status: report ? "plan_confirmed" : "discussing",
    active_dataset_id: datasetId,
    datasets: datasetId
      ? [
          {
            dataset_id: datasetId,
            name,
            profile: PROFILE,
            type_confirmed: true,
            active: true,
          },
        ]
      : [],
    report,
    report_id: report ? "r1" : null,
  };
}

function setup(sessions: SessionItem[], snapshots: Record<string, () => unknown>) {
  mockFetch([
    { path: "/sessions", method: "GET", respond: () => jsonResponse({ sessions }) },
    {
      path: "/capabilities",
      method: "GET",
      respond: () => jsonResponse({ tools: [], charts: [], planned: [], methodology: "m" }),
    },
    { path: "/templates", method: "GET", respond: () => jsonResponse({ templates: [] }) },
    { path: "/sessions/s1/workspace/d1/activate", method: "POST",
      respond: () => jsonResponse({ dataset_id: "d1", name: "first.csv", profile: PROFILE }) },
    { path: "/sessions/s1/workspace/d2/activate", method: "POST",
      respond: () => jsonResponse({ dataset_id: "d2", name: "second.csv", profile: PROFILE }) },
    ...Object.entries(snapshots).map(([path, respond]) => ({
      path,
      method: "GET",
      respond: () => jsonResponse(respond()),
    })),
  ]);
}

beforeEach(() => {
  installFakeWebSocket();
  localStorage.clear();
  vi.spyOn(console, "error").mockImplementation(() => {});
});

describe("App 刷新恢复（工作区与会话区同源）", () => {
  it("刷新后自动回到会话，右栏由快照恢复画像与报告，回放重复帧不堆叠", async () => {
    setup([{ session_id: "s1", dataset_id: "d1", name: "cohort.csv", status: "delivered" }], {
      "/sessions/s1/workspace": () => snapshotOf("s1", "d1", "cohort.csv", REPORT_WITH_ID),
    });

    render(<App />);

    // 不需要点击会话 Tab：自动选中 → WS 连接 → 右栏与左栏同属 s1
    expect(await screen.findByText("已连接")).toBeInTheDocument();
    expect(await screen.findByText("数据画像")).toBeInTheDocument();
    expect(await screen.findByText("统计表交付（1）")).toBeInTheDocument();

    // 回放同一份报告（report_id 相同）不得堆出第二份
    act(() => {
      FakeWebSocket.latest().emit({ type: "review_request", report: REPORT_WITH_ID, seq: 5 });
    });
    expect(screen.getByText("统计表交付（1）")).toBeInTheDocument();
  });

  it("切到没有数据集的会话：右栏清空，不残留上一个会话的表与报告", async () => {
    setup(
      [
        { session_id: "s1", dataset_id: "d1", name: "cohort.csv", status: "delivered" },
        { session_id: "s2", dataset_id: null, name: "未绑定", status: "discussing" },
      ],
      {
        "/sessions/s1/workspace": () => snapshotOf("s1", "d1", "cohort.csv", REPORT_WITH_ID),
        "/sessions/s2/workspace": () => snapshotOf("s2", null, "未绑定", null),
      }
    );

    render(<App />);
    expect(await screen.findByText("统计表交付（1）")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /^会话 2/ }));

    expect(
      await screen.findByText("上传数据并确认方案后，数据画像与图表将展示在这里")
    ).toBeInTheDocument();
    expect(screen.queryByText("统计表交付（1）")).not.toBeInTheDocument();
  });

  it("后端缺快照接口（旧进程 404）时给出可执行提示，而不是静默空白", async () => {
    mockFetch([
      {
        path: "/sessions",
        method: "GET",
        respond: () =>
          jsonResponse({
            sessions: [
              { session_id: "s1", dataset_id: "d1", name: "cohort.csv", status: "discussing" },
            ],
          }),
      },
      {
        path: "/capabilities",
        method: "GET",
        respond: () => jsonResponse({ tools: [], charts: [], planned: [], methodology: "m" }),
      },
      { path: "/templates", method: "GET", respond: () => jsonResponse({ templates: [] }) },
      {
        path: "/sessions/s1/workspace",
        method: "GET",
        respond: () => jsonResponse({ detail: "Not Found" }, 404),
      },
    ]);

    render(<App />);

    expect(
      await screen.findByText(/后端未提供工作区快照接口（404）/)
    ).toBeInTheDocument();
  });

  it("回放重放了历史 progress 帧：resumed 阶段校正后不卡在「执行中」", async () => {
    setup([{ session_id: "s1", dataset_id: "d1", name: "cohort.csv", status: "discussing" }], {
      "/sessions/s1/workspace": () => snapshotOf("s1", "d1", "cohort.csv", null),
    });

    render(<App />);
    expect(await screen.findByText("已连接")).toBeInTheDocument();
    const socket = FakeWebSocket.latest();

    // 事件流里的历史进度帧（进程重启后任务其实已不在）
    act(() => {
      socket.emit({ type: "progress", stage: "executing", step: 1, total: 2, title: "分布统计", seq: 1 });
    });
    const input = screen.getByPlaceholderText("描述分析目标，或对方案提出修正意见…");
    expect(input).toBeDisabled();

    // 服务端 resume 声明的当前阶段才是真相：回到讨论态，输入必须可用
    act(() => {
      socket.emit({ type: "resumed", stage: "discussion", seq: 2 });
    });
    expect(
      screen.getByPlaceholderText("描述分析目标，或对方案提出修正意见…")
    ).not.toBeDisabled();
  });

  it("报告比画像先到（刷新回放）：先挂占位，快照到达后迁移到真实数据集", async () => {
    const gate: { release?: () => void } = {};
    mockFetch([
      {
        path: "/sessions",
        method: "GET",
        respond: () =>
          jsonResponse({
            sessions: [
              { session_id: "s1", dataset_id: "d1", name: "cohort.csv", status: "plan_confirmed" },
            ],
          }),
      },
      {
        path: "/capabilities",
        method: "GET",
        respond: () => jsonResponse({ tools: [], charts: [], planned: [], methodology: "m" }),
      },
      { path: "/templates", method: "GET", respond: () => jsonResponse({ templates: [] }) },
      {
        path: "/sessions/s1/workspace",
        method: "GET",
        // 快照挂起，保证回放帧先到（模拟事件流比 REST 快）
        respond: () =>
          new Promise<Response>((resolve) => {
            gate.release = () =>
              resolve(jsonResponse(snapshotOf("s1", "d1", "cohort.csv", null)));
          }),
      },
    ]);

    render(<App />);
    expect(await screen.findByText("已连接")).toBeInTheDocument();

    act(() => {
      FakeWebSocket.latest().emit({ type: "review_request", report: REPORT_WITH_ID, seq: 3 });
    });
    expect(await screen.findByText("统计表交付（1）")).toBeInTheDocument();

    act(() => {
      gate.release?.();
    });

    // 占位迁移到真实数据集：统计表仍只有一份，画像换成真实表
    expect(await screen.findByText("cohort.csv")).toBeInTheDocument();
    expect(screen.getByText("统计表交付（1）")).toBeInTheDocument();
  });
});

it("快照之后到达的旧画像只回放通知，实时改型仍更新画像", async () => {
  const snapshot = snapshotOf("s1", "d1", "mixed.csv", null);
  setup([{ session_id: "s1", dataset_id: "d1", name: "mixed.csv", status: "discussing" }], {
    "/sessions/s1/workspace": () => ({ ...snapshot, profile_seq: 5 }),
  });
  render(<App />);
  const select = await screen.findByLabelText("group 的列类型");
  const oldProfile = {
    ...PROFILE,
    columns: { ...PROFILE.columns, group: { ...PROFILE.columns.group, missing: 2 } },
  };
  const ws = FakeWebSocket.latest();
  act(() => {
    ws.emit({ type: "data_profile", dataset_id: "d1", name: "mixed.csv", profile: oldProfile, seq: 4 });
    ws.emit({ type: "type_confirmed", dataset_id: "d1", updated: ["group"], profile: oldProfile, seq: 5 });
  });
  expect(screen.getByText(/列类型已更新.*group/)).toBeInTheDocument();
  expect(select.closest("tr")?.cells[3]).toHaveTextContent("0");
  const profile = {
    ...PROFILE,
    columns: { ...PROFILE.columns, group: { ...PROFILE.columns.group, type: "text" } },
  };
  act(() => ws.emit({ type: "type_confirmed", dataset_id: "d1", profile, seq: 6 }));
  expect(select).toHaveValue("text");
});

it("同时等待确认的会话各自提交本表的类型", async () => {
  setup([
    { session_id: "s1", dataset_id: "d1", name: "first.csv", status: "discussing" },
    { session_id: "s2", dataset_id: "d2", name: "second.csv", status: "discussing" },
  ], {
    "/sessions/s1/workspace": () => snapshotOf("s1", "d1", "first.csv", null),
    "/sessions/s2/workspace": () => snapshotOf("s2", "d2", "second.csv", null),
  });
  render(<App />);
  await screen.findByText("数据画像");
  function review(dataset_id: string, type: string) {
    act(() => FakeWebSocket.latest().emit({
      type: "type_review", dataset_id, message: "请确认",
      columns: [{ name: "same", type, missing: 0 }],
    }));
  }
  review("d1", "datetime");
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: /^会话 2/ })); });
  review("d2", "boolean");
  expect(screen.getByLabelText("same 的列类型")).toHaveValue("boolean");
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: /^会话 1/ })); });
  expect(screen.getByLabelText("same 的列类型")).toHaveValue("datetime");
  fireEvent.click(screen.getByRole("button", { name: "确认类型，开始讨论" }));
  expect(FakeWebSocket.latest().sent).toContainEqual({ type: "type_confirm", types: { same: "datetime" } });
});

it.each([[5, "categorical"], [6, "text"]] as const)(
  "快照迟到时，与事件序号 %i 比较，正确选择画像",
  async (seq, expected) => {
    let resolveSnapshot!: (response: Response) => void;
    const pending = new Promise<Response>((resolve) => { resolveSnapshot = resolve; });
    const session = { session_id: "s1", dataset_id: "d1", name: "mixed.csv", status: "discussing" };
    mockFetch([
      { path: "/sessions", method: "GET", respond: () => jsonResponse({ sessions: [session] }) },
      { path: "/sessions/s1/workspace", method: "GET", respond: () => pending },
      { path: "/capabilities", method: "GET", respond: () => jsonResponse({ tools: [], charts: [], planned: [] }) },
      { path: "/templates", method: "GET", respond: () => jsonResponse({ templates: [] }) },
    ]);
    render(<App />);
    await screen.findByRole("button", { name: /^会话 1/ });
    const profile = { ...PROFILE, columns: { ...PROFILE.columns, group: { ...PROFILE.columns.group, type: "text" } } };
    act(() => FakeWebSocket.latest().emit({ type: "data_profile", dataset_id: "d1", name: "mixed.csv", profile, seq }));
    expect(screen.getByLabelText("group 的列类型")).toHaveValue("text");
    await act(async () => {
      resolveSnapshot(jsonResponse({ ...snapshotOf("s1", "d1", "mixed.csv", null), profile_seq: 5 }));
    });
    expect(screen.getByLabelText("group 的列类型")).toHaveValue(expected);
  },
);

it("快照和回放按报告的来源表归档，切换到原表才显示该报告", async () => {
  const report = { ...REPORT_WITH_ID, dataset_id: "d1" };
  localStorage.setItem("medsta_token", "demo");
  const snapshot = snapshotOf("s1", "d2", "second.csv", report);
  snapshot.datasets.push({ ...snapshot.datasets[0], dataset_id: "d1", name: "first.csv", active: false });
  setup([{ session_id: "s1", dataset_id: "d2", name: "second.csv", status: "delivered" }], {
    "/sessions/s1/workspace": () => snapshot,
  });
  render(<App />);
  const tab = await screen.findByText("first.csv");
  expect(screen.queryByText("统计表交付（1）")).not.toBeInTheDocument();
  act(() => {
    FakeWebSocket.latest().emit({ type: "review_request", report, seq: 10 });
  });
  expect(screen.queryByText("统计表交付（1）")).not.toBeInTheDocument();
  expect(screen.getByRole("link", { name: "查看图表" })).toHaveAttribute(
    "href", "/data/s1/d1/artifacts/step_0_describe_histogram.png?token=demo"
  );
  await act(async () => fireEvent.click(tab));
  expect(await screen.findByText("统计表交付（1）")).toBeInTheDocument();
});

it("快照先到再回放两轮报告时，导出链接指向最后一轮", async () => {
  setup([{ session_id: "s1", dataset_id: "d1", name: "cohort.csv", status: "delivered" }], {
    "/sessions/s1/workspace": () => snapshotOf("s1", "d1", "cohort.csv", REPORT_WITH_ID),
  });
  render(<App />);
  await screen.findByRole("link", { name: "导出报告" });
  act(() => {
    const ws = FakeWebSocket.latest();
    ws.emit({ type: "review_request", report: { ...REPORT, report_id: "old" }, seq: 1 });
    ws.emit({ type: "review_request", report: REPORT_WITH_ID, seq: 2 });
  });
  expect(screen.getByRole("link", { name: "导出报告" })).toHaveAttribute(
    "href", "/report/s1?style=academic&format=docx&report_id=r1"
  );
});

it("补绘只替换对应报告的审阅卡，先前图表保持可访问", async () => {
  setup([{ session_id: "s1", dataset_id: "d1", name: "cohort.csv", status: "delivered" }], {
    "/sessions/s1/workspace": () => snapshotOf("s1", "d1", "cohort.csv", null),
  });
  render(<App />);
  await screen.findByText("已连接");
  const review = (id: string, file: string, updated = false) => ({
    type: "review_request" as const, updated,
    report: { ...REPORT, dataset_id: "d1", report_id: id, steps: [{ ...REPORT.steps[0], artifact: file }] },
  });
  act(() => {
    const ws = FakeWebSocket.latest();
    ws.emit(review("old", "first.png"));
    ws.emit(review("new", "second.png"));
    ws.emit(review("new", "revised.png", true));
  });
  expect(screen.getAllByRole("link", { name: "查看图表" }).map((link) => link.getAttribute("href")))
    .toEqual(["/data/s1/d1/artifacts/first.png", "/data/s1/d1/artifacts/revised.png"]);
});

it("旧多表报告缺少来源时仍可取表，不拼接当前表的图表地址", async () => {
  const snapshot = snapshotOf("s1", "d2", "second.csv", REPORT_WITH_ID);
  snapshot.datasets.push({ ...snapshot.datasets[0], dataset_id: "d1", name: "first.csv", active: false });
  setup([{ session_id: "s1", dataset_id: "d2", name: "second.csv", status: "delivered" }], {
    "/sessions/s1/workspace": () => snapshot,
  });
  render(<App />);
  await screen.findByText("first.csv");
  act(() => {
    FakeWebSocket.latest().emit({ type: "review_request", report: REPORT_WITH_ID, seq: 12 });
  });
  expect(screen.getByRole("link", { name: "CSV" })).toHaveAttribute("href", "/export/s1/0?format=csv&report_id=r1");
  expect(screen.queryByRole("link", { name: "导出报告" })).toBeNull();
  expect(screen.queryByRole("link", { name: "查看图表" })).toBeNull();
  expect(document.querySelector('img[src*="/artifacts/"]')).toBeNull();
});

it("清空后屏蔽旧卡图表链接，复用文件名的新报告仍可打开", async () => {
  setup([{ session_id: "s1", dataset_id: "d1", name: "cohort.csv", status: "delivered" }], {
    "/sessions/s1/workspace": () => snapshotOf("s1", "d1", "cohort.csv", null),
  });
  render(<App />);
  await screen.findByText("已连接");
  const ws = FakeWebSocket.latest();
  const report = { ...REPORT_WITH_ID, dataset_id: "d1" };
  act(() => { ws.emit({ type: "review_request", report, seq: 2 }); });
  expect(screen.getByRole("link", { name: "查看图表" })).toBeInTheDocument();
  act(() => { ws.emit({ type: "workspace_outputs_cleared", seq: 3 }); });
  expect(screen.queryByRole("link", { name: "查看图表" })).toBeNull();
  act(() => { ws.emit({ type: "review_request", report: { ...report, report_id: "r2" }, seq: 4 }); });
  expect(screen.getAllByRole("link", { name: "查看图表" })).toHaveLength(1);
});

it("历史按来源表恢复，迟到的清空和回放不覆盖快照", async () => {
  const snapshot = snapshotOf("s1", "d1", "first.csv", { ...REPORT_WITH_ID, dataset_id: "d1" });
  snapshot.datasets.push({ ...snapshot.datasets[0], dataset_id: "d2", name: "second.csv", active: false });
  const old = { ...REPORT, dataset_id: "d1", report_id: "old" };
  setup([{ session_id: "s1", dataset_id: "d1", name: "first.csv", status: "delivered" }], {
    "/sessions/s1/workspace": () => ({
      ...snapshot, profile_seq: 8, previous_reports: [old, { ...old, dataset_id: "d2", report_id: "other" }],
    }),
  });
  render(<App />);
  await screen.findByText("统计表交付（2）");
  act(() => {
    const ws = FakeWebSocket.latest();
    ws.emit({ type: "workspace_outputs_cleared", seq: 3 });
    ws.emit({ type: "review_request", report: old, seq: 4 });
  });
  expect(screen.getByLabelText("报告轮次")).toHaveValue("r1");
  await act(async () => fireEvent.click(screen.getByText("second.csv")));
  expect(await screen.findByText("统计表交付（1）")).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "导出报告" }).getAttribute("href")).toContain("report_id=other");
});

it.each([true, false])("保留快照读取期间的新报告，期间清空=%s", async (clear) => {
  let resolveSnapshot!: (response: Response) => void;
  const pending = new Promise<Response>((resolve) => { resolveSnapshot = resolve; });
  const session = { session_id: "s1", dataset_id: "d1", name: "mixed.csv", status: "delivered" };
  mockFetch([
    { path: "/sessions", method: "GET", respond: () => jsonResponse({ sessions: [session] }) },
    { path: "/sessions/s1/workspace", method: "GET", respond: () => pending },
    { path: "/capabilities", method: "GET", respond: () => jsonResponse({ tools: [], charts: [], planned: [] }) },
    { path: "/templates", method: "GET", respond: () => jsonResponse({ templates: [] }) },
  ]);
  render(<App />);
  await screen.findByText("已连接");
  act(() => {
    const ws = FakeWebSocket.latest();
    if (clear) ws.emit({ type: "workspace_outputs_cleared", seq: 6 });
    ws.emit({ type: "review_request", seq: 7, report: { ...REPORT, dataset_id: "d1", report_id: "live" } });
  });
  await act(async () => resolveSnapshot(jsonResponse({
    ...snapshotOf("s1", "d1", "mixed.csv", REPORT_WITH_ID), previous_reports: [], profile_seq: 5,
  })));
  expect(screen.getByText(clear ? "统计表交付（1）" : "统计表交付（2）")).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "导出报告" }).getAttribute("href")).toContain("report_id=live");
});

it("快照后的迟到回放按序插入旧轮，不回退补绘或导出轮次", async () => {
  setup([{ session_id: "s1", dataset_id: "d1", name: "mixed.csv", status: "delivered" }], {
    "/sessions/s1/workspace": () => ({
      ...snapshotOf("s1", "d1", "mixed.csv", null), profile_seq: 5, previous_reports: [],
    }),
  });
  render(<App />);
  await screen.findByLabelText("group 的列类型");
  const event = (seq: number, id: string, updated = false) => ({
    type: "review_request" as const, seq, updated,
    report: {
      ...REPORT, report_id: id, dataset_id: "d1",
      steps: [{ ...REPORT.steps[0], artifact: `chart-${seq}.png` }],
    },
  });
  act(() => {
    const ws = FakeWebSocket.latest();
    ws.emit(event(7, "latest"));
    ws.emit(event(9, "latest", true));
    ws.emit(event(8, "latest", true));
    ws.emit(event(6, "prior"));
  });
  expect(screen.getByLabelText("报告轮次")).toHaveValue("latest");
  expect(screen.getByText("统计表交付（2）")).toBeInTheDocument();
  expect(document.querySelector('img[src*="chart-9.png"]')).toBeInTheDocument();
  expect(document.querySelector('a[href*="chart-8.png"]')).toBeNull();
});

it("来源未知的旧多表归档单列，不进入任何表的报告轮次", async () => {
  const snapshot = snapshotOf("s1", "d2", "second.csv", { ...REPORT_WITH_ID, dataset_id: "d2" });
  snapshot.datasets.push({ ...snapshot.datasets[0], dataset_id: "d1", name: "first.csv", active: false });
  setup([{ session_id: "s1", dataset_id: "d2", name: "second.csv", status: "delivered" }], {
    "/sessions/s1/workspace": () => ({
      ...snapshot, profile_seq: 8, previous_reports: [{ ...REPORT, report_id: "legacy" }],
    }),
  });
  render(<App />);
  const tab = await screen.findByText("first.csv");
  expect(screen.queryByLabelText("报告轮次")).toBeNull();
  expect(screen.getByText("来源未知的旧结果表（1）")).toBeInTheDocument();
  expect(screen.getByText("统计表交付（1）")).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "导出报告" }).getAttribute("href")).toContain("report_id=r1");
  await act(async () => fireEvent.click(tab));
  expect(screen.queryByRole("link", { name: "导出报告" })).toBeNull();
  expect(screen.getByRole("link", { name: "CSV" }).getAttribute("href")).toContain("report_id=legacy");
});

it("精简回放保留旧轮次的检验提醒，并引导用户在工作区查看数据", async () => {
  setupHistory([]);
  render(<App />);
  await screen.findByLabelText("报告轮次");
  act(() => FakeWebSocket.latest().emit({
    type: "review_request", seq: 2, summary_only: true,
    report: {
      report_id: "old", dataset_id: "d1",
      steps: [{ ...REPORT.steps[0], result: { multiplicity_warning: "请使用校正值" } }],
    },
  }));
  expect(screen.queryByText("原始 JSON")).toBeNull();
  expect(screen.getByText(/在工作区选择对应轮次/)).toBeInTheDocument();
  expect(screen.getByText("请使用校正值")).toBeInTheDocument();
});

const compactPage = {
  items: [{ report_id: "old", dataset_id: "d1", title: "上轮描述" }], total: 2, next_before: "old",
};

function setupHistory(
  routes: Parameters<typeof mockFetch>[0], pages: Record<string, typeof compactPage> = {},
) {
  const session = { session_id: "s1", dataset_id: "d1", name: "one.csv", status: "delivered" };
  const snapshot = snapshotOf("s1", "d1", "one.csv", { ...REPORT_WITH_ID, dataset_id: "d1" });
  snapshot.datasets.push({ ...snapshot.datasets[0], dataset_id: "d2", name: "second.csv", active: false });
  return mockFetch([
    { path: "/sessions", respond: () => jsonResponse({ sessions: [session] }) },
    { path: "/sessions/s1/workspace", respond: () => jsonResponse({
      ...snapshot, profile_seq: 10, previous_reports: [], report_pages: { d1: compactPage, ...pages },
    }) },
    { path: "/capabilities", respond: () => jsonResponse({ tools: [], charts: [], planned: [] }) },
    { path: "/templates", respond: () => jsonResponse({ templates: [] }) },
    ...snapshot.datasets.map(({ dataset_id, name, profile }) => ({
      path: `/sessions/s1/workspace/${dataset_id}/activate`, method: "POST",
      respond: () => jsonResponse({ dataset_id, name, profile }),
    })),
    ...routes,
  ]);
}

it("精简快照按表翻页，按需载入一轮，失败可重试", async () => {
  let attempts = 0;
  const fetcher = setupHistory([
    { path: "/sessions/s1/reports", respond: () => jsonResponse({
      items: [{ report_id: "first", dataset_id: "d1", title: "最早一轮" }], total: 2, next_before: null,
    }) },
    { path: "/sessions/s1/reports/first", respond: () => ++attempts === 1
      ? jsonResponse({ detail: "unavailable" }, 404)
      : jsonResponse({ ...REPORT, report_id: "first", dataset_id: "d1" }) },
  ]);
  render(<App />);
  const rounds = await screen.findByLabelText("报告轮次");
  expect(fetcher).toHaveBeenCalledWith("/sessions/s1/workspace?history=compact", expect.anything());
  expect(rounds).toHaveValue("r1");
  expect(screen.getByText(/第 2 轮 · 上轮描述/)).toBeInTheDocument();
  fireEvent.click(screen.getByText("加载更早轮次"));
  await screen.findByRole("option", { name: /第 1 轮 · 最早一轮/ });
  expect(fetcher.mock.calls.some(([url]) => String(url).includes("reports?dataset_id=d1&before=old"))).toBe(true);
  expect(attempts).toBe(0);
  fireEvent.change(rounds, { target: { value: "first" } });
  fireEvent.click(await screen.findByText("重试加载报告"));
  await screen.findByText("统计表交付（2）");
  expect(screen.getByRole("link", { name: "导出报告" }).getAttribute("href")).toContain("report_id=first");
  fireEvent.change(rounds, { target: { value: "r1" } });
  expect(screen.getByText("统计表交付（1）")).toBeInTheDocument();
});

it("在另一张表翻页后返回原表，显示和导出都回到最新轮次", async () => {
  setupHistory([
    { path: "/sessions/s1/reports", respond: (_, url) => {
      const dataset_id = new URL(url, location.origin).searchParams.get("dataset_id");
      return jsonResponse({
        items: [{ report_id: dataset_id + "-first", dataset_id, title: dataset_id + " 首轮" }],
        total: 2, next_before: null,
      });
    } },
    { path: "/sessions/s1/reports/d1-first", respond: () =>
      jsonResponse({ ...REPORT, report_id: "d1-first", dataset_id: "d1" }) },
    { path: "/sessions/s1/reports/d2-last", respond: () =>
      jsonResponse({ ...REPORT, report_id: "d2-last", dataset_id: "d2" }) },
  ], { d2: {
    items: [{ report_id: "d2-last", dataset_id: "d2", title: "第二张表" }], total: 2, next_before: "d2-last",
  } });
  render(<App />);
  fireEvent.click(await screen.findByText("加载更早轮次"));
  await screen.findByRole("option", { name: /d1 首轮/ });
  fireEvent.change(screen.getByLabelText("报告轮次"), { target: { value: "d1-first" } });
  await screen.findByText("统计表交付（2）");
  await act(async () => fireEvent.click(screen.getByText("second.csv")));
  fireEvent.click(screen.getByText("加载更早轮次"));
  await screen.findByRole("option", { name: /d2 首轮/ });
  await act(async () => fireEvent.click(screen.getByText("one.csv", { selector: "button" })));
  expect(screen.getByLabelText("报告轮次")).toHaveValue("r1");
  expect(screen.getByRole("link", { name: "导出报告" }).getAttribute("href")).toContain("report_id=r1");
});

it.each(["切表", "清空"])("历史明细晚于%s时不能重新挂回", async (action) => {
  let resolve!: (response: Response) => void;
  const pending = new Promise<Response>(done => { resolve = done; });
  setupHistory([{ path: "/sessions/s1/reports/old", respond: () => pending }]);
  render(<App />);
  fireEvent.change(await screen.findByLabelText("报告轮次"), { target: { value: "old" } });
  await screen.findByText("正在加载报告…");
  if (action === "切表") fireEvent.click(screen.getByText("second.csv"));
  else act(() => FakeWebSocket.latest().emit({ type: "workspace_outputs_cleared", seq: 11 }));
  await act(async () => resolve(jsonResponse({ ...REPORT, report_id: "old", dataset_id: "d1" })));
  expect(screen.queryByLabelText("报告轮次")).toBeNull();
  expect(screen.queryByRole("link", { name: "CSV" })).toBeNull();
});
