import { describe, expect, it } from "vitest";

import { API_BASE_URL, reportUrl } from "@/lib/api";

describe("reportUrl", () => {
  it("builds a Markdown report URL", () => {
    expect(reportUrl(7, "md")).toBe(`${API_BASE_URL}/api/projects/7/report?format=md`);
  });
  it("builds a JSON report URL", () => {
    expect(reportUrl(7, "json")).toBe(
      `${API_BASE_URL}/api/projects/7/report?format=json`,
    );
  });
});
