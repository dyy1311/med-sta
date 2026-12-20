import { fireEvent, render, screen } from "@testing-library/react";
import { it, expect, vi } from "vitest";
import ClearOutputsDialog from "./ClearOutputsDialog";

it.each(["Escape", "取消", "确认清空"])("%s 只触发对应操作", (action) => {
  const cancel = vi.fn();
  const confirm = vi.fn();
  const { unmount } = render(<ClearOutputsDialog onConfirm={confirm} onCancel={cancel} />);
  if (action === "Escape") fireEvent.keyDown(window, { key: "Escape" });
  else fireEvent.click(screen.getByRole("button", { name: action }));
  unmount();
  fireEvent.keyDown(window, { key: "Escape" });
  expect(cancel).toHaveBeenCalledTimes(action === "确认清空" ? 0 : 1);
  expect(confirm).toHaveBeenCalledTimes(action === "确认清空" ? 1 : 0);
});
