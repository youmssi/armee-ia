import { act, renderHook } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { classify, type LiveSource, useLiveRun } from "@/lib/live";

interface Cbs {
  msg?: (d: string) => void;
  end?: () => void;
  err?: () => void;
  open?: () => void;
  closed?: boolean;
}

function makeSource(): { src: LiveSource; cbs: Cbs } {
  const cbs: Cbs = {};
  const src: LiveSource = {
    onMessage: (cb) => {
      cbs.msg = cb;
    },
    onEnd: (cb) => {
      cbs.end = cb;
    },
    onError: (cb) => {
      cbs.err = cb;
    },
    onOpen: (cb) => {
      cbs.open = cb;
    },
    close: () => {
      cbs.closed = true;
    },
  };
  return { src, cbs };
}

describe("classify", () => {
  it("splits attack_step into ground truth and keeps the earliest ts as t0", () => {
    const tl = classify([
      { ts: 10, type: "auth_ok" },
      { ts: 9, type: "attack_step", phase: "lateral_movement", target: "ws2" },
      { ts: 11, type: "port_probe" },
    ]);
    expect(tl.t0).toBe(9);
    expect(tl.events.map((e) => e.type)).toEqual(["auth_ok", "port_probe"]);
    expect(tl.groundtruth).toHaveLength(1);
  });

  it("is empty-safe", () => {
    expect(classify([])).toEqual({ t0: 0, events: [], groundtruth: [] });
  });
});

describe("useLiveRun", () => {
  it("accumulates records and tracks connection status to end", () => {
    const { src, cbs } = makeSource();
    const factory = () => src;
    const { result } = renderHook(() => useLiveRun("http://hq", "r1", factory));

    expect(result.current.status).toBe("connecting");
    act(() => cbs.open?.());
    expect(result.current.status).toBe("live");

    act(() => cbs.msg?.(JSON.stringify({ ts: 1, type: "auth_ok" })));
    act(() => cbs.msg?.(JSON.stringify({ ts: 2, type: "port_probe" })));
    expect(result.current.records).toHaveLength(2);

    act(() => cbs.end?.());
    expect(result.current.status).toBe("ended");
    expect(cbs.closed).toBe(true);
  });

  it("does nothing without a url", () => {
    let opened = false;
    const factory = () => {
      opened = true;
      return makeSource().src;
    };
    const { result } = renderHook(() => useLiveRun(null, "r1", factory));
    expect(opened).toBe(false);
    expect(result.current.records).toEqual([]);
  });
});
