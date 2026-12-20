import { fireEvent, render, screen } from "@testing-library/react";
import { it, expect, vi } from "vitest";
import TypeReviewCard from "./TypeReviewCard";

it("类型确认卡保留日期、布尔和文本的原值，并可改为其他类型", () => {
  const types = ["datetime", "boolean", "text"];
  const columns = types.map((type) => ({ name: type, type, missing: 0 }));
  const onConfirm = vi.fn();
  render(<TypeReviewCard request={{ columns, message: "请确认" }} submitting={false} onConfirm={onConfirm} />);
  const selects = screen.getAllByRole("combobox");
  selects.forEach((select, index) => {
    expect(select).toHaveValue(types[index]);
    expect((select as HTMLSelectElement).options).toHaveLength(7);
  });
  const confirm = screen.getByRole("button", { name: "确认类型，开始讨论" });
  fireEvent.click(confirm);
  expect(onConfirm).toHaveBeenCalledWith({ datetime: "datetime", boolean: "boolean", text: "text" });
  fireEvent.change(selects[0], { target: { value: "text" } });
  fireEvent.click(confirm);
  expect(onConfirm).toHaveBeenLastCalledWith({ datetime: "text", boolean: "boolean", text: "text" });
});
