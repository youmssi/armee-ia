import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { FusionPicture } from "@/components/FusionPicture";
import type { Fusion } from "@/lib/competency";

const fusion: Fusion = {
  host: "ws2",
  autonomy: { autonomy: 1.0, grade: 1.0, offline_cycles: 4, productive_cycles: 4 },
  capacity: { capacity: 84, carried: 84, gathered_offline: 84, budget: 50, grade: 0.63 },
  reconstitute: {
    confirmed: 4,
    partial: 4,
    confirmed_records: 84,
    partial_records: 84,
    partial_share: 0.5,
  },
  correlate: {
    exchanges: [
      {
        endpoints: ["10.66.2.21:2222", "10.66.2.22:49264"],
        hosts: ["ws1", "ws2"],
        quality: "confirmed",
        confidence: 1.0,
      },
    ],
    confirmed: 1,
    half: 0,
  },
  fuse: {
    host: "ws2",
    corroborated: true,
    corroborating_flows: 1,
    lifted: 4,
    lifted_records: 84,
    confirmed: 8,
    partial: 0,
  },
};

describe("FusionPicture", () => {
  it("shows the reconstituted fragments, firm against partial (ARM-93)", () => {
    const { container } = render(<FusionPicture fusion={fusion} />);
    const recon = container.querySelector('[data-testid="reconstitute"]') as HTMLElement;
    expect(recon.querySelector("[data-confirmed]")?.textContent).toBe("4");
    expect(recon.querySelector("[data-partial]")?.textContent).toBe("4");
    expect(recon.querySelector("[data-share]")?.textContent).toBe("50 %");
  });

  it("shows the correlated flow confirmed from both ends (ARM-94)", () => {
    const { container } = render(<FusionPicture fusion={fusion} />);
    const corr = container.querySelector('[data-testid="correlate"]') as HTMLElement;
    expect(corr.querySelector("[data-corr-confirmed]")?.textContent).toBe("1");
    const exchange = corr.querySelector("[data-exchange]") as HTMLElement;
    expect(exchange.getAttribute("data-quality")).toBe("confirmed");
  });

  it("shows a confirmed flow raising the partial fragments (ARM-95)", () => {
    const { container } = render(<FusionPicture fusion={fusion} />);
    const fuse = container.querySelector('[data-testid="fuse"]') as HTMLElement;
    expect(fuse.getAttribute("data-corroborated")).toBe("true");
    expect(fuse.querySelector("[data-lifted]")?.textContent).toBe("4");
  });

  it("shows the implant's autonomy and capacity (ARM-98)", () => {
    const { container } = render(<FusionPicture fusion={fusion} />);
    const m = container.querySelector('[data-testid="measures"]') as HTMLElement;
    expect(m.querySelector("[data-autonomy]")?.textContent).toBe("100 %");
    expect(m.querySelector("[data-capacity]")?.textContent).toBe("63 %");
  });

  it("has an empty state when there is no fusion capture", () => {
    const { getByText } = render(<FusionPicture fusion={null} />);
    expect(getByText(/Pas encore/)).toBeTruthy();
  });
});
