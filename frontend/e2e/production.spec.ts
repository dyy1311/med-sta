import { expect, test, type Page } from "@playwright/test";
import { execFileSync, spawn } from "node:child_process";
import { once } from "node:events";
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";

const python = process.env.MEDSTA_PYTHON ?? "python";

// Use the built application on a private loopback port. Never read personal sessions or call a provider.
async function start(root: string, mode: "token" | "account", port = 0) {
  const server = spawn(python, [
    "-c", [
      "import socket, sys, uvicorn",
      "sock = socket.create_server(('127.0.0.1', int(sys.argv[1])))",
      "print('PORT', sock.getsockname()[1], flush=True)",
      "uvicorn.run('medsta.app:app', fd=sock.fileno(), access_log=False)",
    ].join("\n"), String(port),
  ], {
    cwd: "../backend",
    env: {
      ...process.env, MEDSTA_DATA_ROOT: root, LLM_BASE_URL: "", LLM_API_KEY: "", LLM_MODEL: "",
      MEDSTA_AUTH_TOKEN: mode === "token" ? "sample-token" : "",
      MEDSTA_USERS: mode === "account" ? "研究员:测试密码" : "",
    },
  });
  const stop = async () => {
    if (server.exitCode !== null || server.signalCode) return;
    const exited = once(server, "exit");
    server.kill();
    await exited;
  };
  try {
    const url = await new Promise<string>((ready, reject) => {
      const timer = setTimeout(() => reject(new Error("Server did not start")), 45_000);
      let log = "";
      server.on("error", reject);
      server.on("exit", () => {
        clearTimeout(timer);
        reject(new Error(log));
      });
      server.stderr.on("data", chunk => { log += chunk.toString(); });
      server.stdout.on("data", chunk => {
        const address = chunk.toString().match(/PORT (\d+)/);
        if (address) {
          clearTimeout(timer);
          ready(`http://127.0.0.1:${address[1]}`);
        }
      });
    });
    await expect.poll(async () => fetch(url + "/health").then(r => r.status).catch(() => 0),
      { timeout: 45_000 }).toBe(200);
    return { url, stop };
  } catch (error) {
    await stop();
    throw error;
  }
}

async function describeValue(page: Page) {
  await page.getByRole("button", { name: "工具装配", exact: true }).click();
  await page.getByLabel("统计工具", { exact: true }).selectOption("describe");
  await page.getByLabel("value", { exact: true }).check();
  await page.getByLabel("图表", { exact: true }).selectOption("histogram");
  await page.getByRole("button", { name: "添加到工作链" }).click();
  await page.getByRole("button", { name: "执行工作链" }).click();
  await page.getByRole("button", { name: /工作区（1）/ }).click();
  await expect(page.getByText("统计表交付（1）")).toBeVisible();
  await expect.poll(() => page.locator('img[src*="/artifacts/"]').first()
    .evaluate((node: HTMLImageElement) => node.naturalWidth)).toBeGreaterThan(0);
}

async function download(page: Page, name: string) {
  const result = page.waitForEvent("download");
  await page.getByRole("link", { name, exact: true }).first().click();
  const file = await result;
  expect(await file.failure()).toBeNull();
  return readFile(await file.path());
}

test("生产版 · 单令牌登录、离线分析、图表与三种报告下载", async ({ page }, info) => {
  const server = await start(info.outputPath("sessions"), "token");
  const errors: string[] = [];
  page.on("pageerror", error => errors.push(error.message));
  try {
    await page.goto(server.url);
    const token = page.getByPlaceholder("访问令牌");
    await token.fill("wrong");
    await page.getByRole("button", { name: "登录" }).click();
    await expect(page.getByText(/令牌无效/)).toBeVisible();
    await token.fill("sample-token");
    await page.getByRole("button", { name: "登录" }).click();
    await page.getByTitle("新建会话空间").click();
    await page.locator('input[type="file"]').first().setInputFiles(resolve("e2e/fixtures/cohort.csv"));
    await expect(page.getByText(/数据「cohort.csv」已绑定/)).toBeVisible();
    await describeValue(page);
    const [header, row] = (await download(page, "CSV")).toString().trim().split(/\r?\n/).map(s => s.split(","));
    expect(Number(row[header.indexOf("mean")])).toBe(4);
    for (const [format, signature] of [["md", "cohort.csv"], ["docx", "word/document.xml"], ["pdf", "%PDF-"]]) {
      await page.getByLabel("报告格式").selectOption(format);
      expect((await download(page, "导出报告")).toString()).toContain(signature);
    }
    expect(errors).toEqual([]);
  } finally {
    await server.stop();
  }
});

test("生产版 · Excel 导入、重启后重新登录、恢复同一会话并继续分析", async ({ page }, info) => {
  const root = info.outputPath("sessions");
  const file = info.outputPath("随访.xlsx");
  execFileSync(python, ["-c", [
    "import sys, openpyxl",
    "book = openpyxl.Workbook()",
    "book.active.append(['分组', 'value'])",
    "for i in range(10): book.active.append(['甲' if i < 5 else '乙', i])",
    "book.save(sys.argv[1])",
  ].join("\n"), file]);
  let server = await start(root, "account");
  const signIn = async () => {
    await page.getByPlaceholder("用户名").fill("研究员");
    await page.getByPlaceholder("密码").fill("测试密码");
    await page.getByRole("button", { name: "登录" }).click();
  };
  try {
    await page.goto(server.url);
    await signIn();
    await page.getByTitle("新建会话空间").click();
    await page.locator('input[type="file"]').first().setInputFiles(file);
    await expect(page.getByText(/数据「随访.xlsx」已绑定/)).toBeVisible();
    await server.stop();
    server = await start(root, "account", Number(new URL(server.url).port));
    await signIn();
    await expect(page.getByText(/当前会话绑定表格：随访.xlsx/)).toBeVisible();
    await describeValue(page);
    await page.reload();
    await page.getByRole("button", { name: /工作区（1）/ }).click();
    await expect(page.getByText("统计表交付（1）")).toBeVisible();
    expect((await download(page, "CSV")).toString()).toContain("4.5");
  } finally {
    await server.stop();
  }
});
