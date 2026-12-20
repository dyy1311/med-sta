import { expect, test } from "@playwright/test";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { loadConfigFromFile } from "vite";

test("开发代理依次使用环境变量、前端配置文件、启动器端口和默认地址", async () => {
  const cwd = process.cwd();
  const dir = mkdtempSync(join(tmpdir(), "medsta-proxy-"));
  const saved = { ...process.env };
  const check = async (target: string) => {
    const result = await loadConfigFromFile(
      { command: "serve", mode: "development" }, join(cwd, "vite.config.ts"), dir,
    );
    expect(result?.config.server?.host).toBe("127.0.0.1");
    const proxy = result?.config.server?.proxy;
    expect(proxy?.["/sessions"]).toBe(target);
    expect(proxy?.["/ws"]).toMatchObject({ target: target.replace(/^http/, "ws"), ws: true });
  };
  try {
    process.chdir(dir);
    delete process.env.MEDSTA_API;
    delete process.env.MEDSTA_DEV_PORT;
    await check("http://127.0.0.1:8000");
    process.env.MEDSTA_DEV_PORT = "9001";
    await check("http://127.0.0.1:9001");
    writeFileSync(".env", "MEDSTA_API=https://example.invalid");
    await check("https://example.invalid");
    process.env.MEDSTA_API = "http://127.0.0.1:8021";
    await check("http://127.0.0.1:8021");
  } finally {
    process.chdir(cwd);
    process.env = saved;
    rmSync(dir, { recursive: true, force: true });
  }
});
