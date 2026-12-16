import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ChainBuilder from "./ChainBuilder";
import { jsonResponse, mockFetch } from "../test/mocks";

/** 内置推荐流程：装配页展示目录，匹配后载入，不自动执行。 */

const TOOLS = {
  tools: [
    {
      name: "describe",
      title: "描述统计",
      category: "描述",
      task: "describe",
      charts: ["histogram", "none"],
      accepts: [],
      params: [{ name: "group_by", type: "column", required: false, description: "", choices: [] }],
    },
  ],
  charts: [{ name: "histogram", label: "histogram" }],
};

beforeEach(() => {
  vi.clearAllMocks();
});

describe("推荐流程", () => {
  it("渲染内置推荐，并请求 /templates/builtin", async () => {
    const spy = mockFetch([
      { path: "/capabilities", method: "GET", respond: () => jsonResponse(TOOLS) },
      { path: "/templates", method: "GET", respond: () => jsonResponse({ templates: [] }) },
      {
        path: "/templates/builtin",
        method: "GET",
        respond: () =>
          jsonResponse({
            recipes: [
              {
                id: "two_group",
                title: "两组比较推荐",
                description: "先看分布再比较",
                skill: "continuous_two_group",
                steps: [],
                slots: [],
              },
            ],
          }),
      },
    ]);
    render(
      <ChainBuilder
        sessionId="s1"
        columns={["value"]}
        columnTypes={{ value: "continuous" }}
        busy={false}
        importSteps={null}
        onRun={vi.fn()}
      />
    );

    expect(await screen.findByTestId("builtin-recipes")).toBeInTheDocument();
    expect(await screen.findByText("两组比较推荐")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "匹配并载入" })).toBeInTheDocument();
    const urls = spy.mock.calls.map((call) => String(call[0]));
    expect(urls.some((url) => url.includes("/templates/builtin"))).toBe(true);
  });
});
