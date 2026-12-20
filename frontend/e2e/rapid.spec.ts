import { expect, test } from "@playwright/test";

for (const bound of [false, true]) {
  test(`新建会话后立即上传，只向新会话发送数据（原会话${bound ? "有表" : "空白"}）`, async ({ page }) => {
    await page.goto("/");
    const create = page.getByTitle("新建会话空间");
    const upload = page.getByTitle("上传新表格（新建工作区）");
    const first = page.waitForResponse(r => r.url().endsWith("/sessions") && r.request().method() === "POST");
    await create.click();
    const oldId = (await (await first).json()).session_id;
    await page.getByText(/新会话已创建/).waitFor();
    if (bound) {
      const dialog = page.waitForEvent("filechooser");
      await upload.click();
      await (await dialog).setFiles("e2e/fixtures/cohort.csv");
      await expect(page.getByText(/数据「cohort.csv」已绑定/)).toBeVisible();
    }

    // Hold the actual create response until the user has chosen a file.
    let finish!: () => void;
    const pending = new Promise<void>(resolve => { finish = resolve; });
    let newId: string | undefined;
    const sent: string[] = [];
    page.on("request", req => {
      if (req.method() === "POST" && req.url().endsWith("/data")) sent.push(new URL(req.url()).pathname);
    });
    await page.route("**/sessions", async route => {
      if (route.request().method() !== "POST") return route.continue();
      const response = await route.fetch();
      newId = (await response.json()).session_id;
      await pending;
      await route.fulfill({ response });
    });
    await create.click();
    const dialog = page.waitForEvent("filechooser");
    await upload.click();
    await (await dialog).setFiles({ name: "second.csv", mimeType: "text/csv", buffer: Buffer.from("value\n3\n5\n") });
    finish();
    await expect(page.getByRole("dialog")).toHaveCount(0, { timeout: 2000 });
    expect(sent).not.toContain(`/sessions/${oldId}/data`);
    await expect(page.getByText(/数据「second.csv」已绑定/)).toBeVisible();
    expect(newId).toBeTruthy();
    expect(sent).toEqual([`/sessions/${newId}/data`]);
  });
}

test("拖到会话里的上传区时，每个文件只上传一次", async ({ page }) => {
  await page.goto("/");
  await page.getByTitle("新建会话空间").click();
  await page.getByText(/新会话已创建/).waitFor();
  const sent: string[] = [];
  page.on("request", req => {
    if (req.method() === "POST" && req.url().endsWith("/data")) sent.push(req.url());
  });
  await page.getByText(/拖拽 CSV/).evaluate(node => {
    const dataTransfer = new DataTransfer();
    dataTransfer.items.add(new File(["value\n3\n5\n"], "drop.csv", { type: "text/csv" }));
    for (const type of ["dragover", "drop"]) {
      node.dispatchEvent(new DragEvent(type, { bubbles: true, cancelable: true, dataTransfer }));
    }
  });
  await expect(page.getByText(/数据「drop.csv」已绑定/).first()).toBeVisible();
  await expect(page.getByTestId("drop-overlay")).toHaveCount(0);
  expect(sent).toHaveLength(1);
});

test("新工作台拖入两个文件，首张绑定后再选择第二张的去向", async ({ page }) => {
  await page.goto("/");
  await page.getByTitle("新建会话空间").click();
  await page.getByText(/新会话已创建/).waitFor();
  await page.locator("main").evaluate(node => {
    const dataTransfer = new DataTransfer();
    for (const name of ["first.csv", "second.csv"]) {
      dataTransfer.items.add(new File(["value\n3\n5\n"], name, { type: "text/csv" }));
    }
    node.dispatchEvent(new DragEvent("drop", { bubbles: true, cancelable: true, dataTransfer }));
  });
  await expect(page.getByText(/数据「first.csv」已绑定/)).toBeVisible();
  await expect(page.getByRole("dialog")).toContainText("second.csv");
  await page.getByRole("button", { name: /加入当前工作区/ }).click();
  await expect(page.getByRole("button", { name: /工作区（2）/ })).toBeVisible();
  await expect(page.getByText(/当前会话绑定表格：/)).toContainText("first.csv");
});
