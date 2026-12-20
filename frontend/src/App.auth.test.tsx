import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import { FakeWebSocket, installFakeWebSocket, jsonResponse, mockFetch } from "./test/mocks";

/** 044 多用户：登录卡、令牌存储、会话列表恢复 */
describe("App 多用户登录（044）", () => {
  beforeEach(() => {
    installFakeWebSocket();
    localStorage.clear();
    vi.spyOn(console, "error").mockImplementation(() => {});
  });

  function setupBackend() {
    let sessionListStatus = 401;
    mockFetch([
      {
        path: "/sessions",
        method: "GET",
        respond: () =>
          sessionListStatus === 401
            ? jsonResponse({ detail: "not logged in" }, 401)
            : jsonResponse({
                sessions: [
                  {
                    session_id: "restored-1",
                    name: "cohort.csv",
                    status: "delivered",
                    dataset_id: "ds1",
                  },
                ],
              }),
      },
      {
        path: "/auth/login",
        method: "POST",
        respond: () => {
          sessionListStatus = 200;
          return jsonResponse({ token: "tok-1", username: "alice" });
        },
      },
      {
        path: "/capabilities",
        method: "GET",
        respond: () => jsonResponse({ tools: [], charts: [], planned: [], methodology: "m" }),
      },
      { path: "/templates", method: "GET", respond: () => jsonResponse({ templates: [] }) },
    ]);
    return () => sessionListStatus;
  }

  it("B6: 401 显示登录卡；登录成功后加载恢复会话列表并存储令牌", async () => {
    const getStatus = setupBackend();
    render(<App />);

    expect(await screen.findByTestId("login-card")).toBeInTheDocument();

    fireEvent.change(screen.getByPlaceholderText("用户名"), { target: { value: "alice" } });
    fireEvent.change(screen.getByPlaceholderText("密码"), { target: { value: "pw1" } });
    fireEvent.click(screen.getByRole("button", { name: "登录" }));

    await waitFor(() => {
      expect(getStatus()).toBe(200);
    });
    expect(await screen.findByRole("button", { name: /^会话（/ })).toBeInTheDocument();
    // 恢复会话条目显示绑定表格名（自动选中后 Tab 与工作区/绑定提示都会出现该名字）
    expect(screen.getAllByText(/cohort\.csv/).length).toBeGreaterThan(0);
    expect(localStorage.getItem("medsta_token")).toBe("tok-1");
  });

  it("B7: 错误凭据提示且不进入主界面（不建立 WS）", async () => {
    setupBackend();
    render(<App />);
    await screen.findByTestId("login-card");

    vi.spyOn(window, "fetch").mockResolvedValueOnce(
      new Response(JSON.stringify({ detail: "用户名或密码错误" }), { status: 401 })
    );
    fireEvent.change(screen.getByPlaceholderText("用户名"), { target: { value: "alice" } });
    fireEvent.change(screen.getByPlaceholderText("密码"), { target: { value: "bad" } });
    fireEvent.click(screen.getByRole("button", { name: "登录" }));

    expect(await screen.findByText("用户名或密码错误")).toBeInTheDocument();
    expect(screen.getByTestId("login-card")).toBeInTheDocument();
  });

  it("单令牌模式先验证再保存，错误时允许重试", async () => {
    const backend = mockFetch([
      { path: "/sessions", method: "GET", respond: () => jsonResponse({ auth_mode: "token" }, 401) },
    ]);
    render(<App />);
    await screen.findByTestId("login-card");
    const input = screen.getByPlaceholderText("访问令牌");
    fireEvent.change(input, { target: { value: "wrong" } });
    fireEvent.click(screen.getByRole("button", { name: "登录" }));
    await screen.findByText(/令牌无效/);
    expect(localStorage.getItem("medsta_token")).toBeNull();
    backend.mockResolvedValueOnce(jsonResponse({ sessions: [] }));
    fireEvent.change(input, { target: { value: "valid" } });
    fireEvent.click(screen.getByRole("button", { name: "登录" }));
    await screen.findByTitle("新建会话空间");
    expect(backend).toHaveBeenCalledWith("/sessions", { headers: { Authorization: "Bearer valid" } });
    expect(localStorage.getItem("medsta_token")).toBe("valid");
  });

  it("后端重启后重新登录，重建同一会话的连接", async () => {
    setupBackend();
    render(<App />);
    const signIn = async () => {
      await screen.findByTestId("login-card");
      fireEvent.click(screen.getByRole("button", { name: "登录" }));
      await screen.findByTitle("新建会话空间");
    };
    await signIn();
    const previous = FakeWebSocket.latest();
    setupBackend();
    act(() => previous.close(4403));
    await signIn();
    expect(FakeWebSocket.latest()).not.toBe(previous);
    expect(FakeWebSocket.latest().url).toContain("/ws/restored-1?token=tok-1");
  });
});
