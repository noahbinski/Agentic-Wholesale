/**
 * Component behaviour, not snapshots.
 *
 * Each test here pins a property the surface contracts require, so a redesign
 * that quietly loses one of them fails rather than looking fine.
 */
import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import {
  FactKindBadge,
  HashDisplay,
  RangeValue,
  StatusBadge,
  UnknownValue,
  capabilityTone,
  checklistTone,
  dealStatusTone,
  factKindTone,
} from "@wholesale-os/ui";

describe("StatusBadge", () => {
  it("conveys status through text, not colour alone", () => {
    render(<StatusBadge tone="critical" label="Blocked" />);
    expect(screen.getByText("Blocked")).toBeInTheDocument();
  });

  it("hides the decorative glyph from assistive technology", () => {
    const { container } = render(<StatusBadge tone="success" label="Available" />);
    const glyph = container.querySelector('[aria-hidden="true"]');
    expect(glyph).not.toBeNull();
    // The label carries the meaning; the glyph only survives greyscale.
    expect(glyph?.textContent).not.toContain("Available");
  });

  it("exposes the longer description to a screen reader", () => {
    render(
      <StatusBadge tone="neutral" label="Not configured" description="An adapter is missing." />,
    );
    expect(screen.getByText(/An adapter is missing/)).toBeInTheDocument();
  });
});

describe("capability tone mapping", () => {
  it("distinguishes a missing adapter from a policy block", () => {
    const notConfigured = capabilityTone("NOT_CONFIGURED");
    const blocked = capabilityTone("BLOCKED_BY_POLICY");
    expect(notConfigured.tone).not.toBe(blocked.tone);
    expect(notConfigured.label).not.toBe(blocked.label);
    expect(notConfigured.meaning).toMatch(/installation/i);
    expect(blocked.meaning).toMatch(/reason code/i);
  });

  it("says an unsupported capability does not exist rather than that it is unavailable", () => {
    expect(capabilityTone("UNSUPPORTED").label).toMatch(/does not exist/i);
  });

  it("reports an unrecognised state instead of guessing a confident default", () => {
    const unknown = capabilityTone("SOMETHING_NEW");
    expect(unknown.tone).toBe("neutral");
    expect(unknown.meaning).toMatch(/not one the interface recognises/i);
  });
});

describe("checklist tone mapping", () => {
  it("treats unresolved as its own state, distinct from satisfied and blocked", () => {
    expect(checklistTone("UNRESOLVED").tone).not.toBe(checklistTone("SATISFIED").tone);
    expect(checklistTone("UNRESOLVED").tone).not.toBe(checklistTone("BLOCKED").tone);
  });
});

describe("FactKindBadge", () => {
  it("gives a hypothesis a different treatment from a fact", () => {
    const fact = factKindTone("FACT");
    const hypothesis = factKindTone("HYPOTHESIS");
    expect(fact.tone).not.toBe(hypothesis.tone);
    expect(hypothesis.hint).toMatch(/never an input/i);
  });

  it("renders a hypothesis in italic so it is distinguishable without colour", () => {
    const { container } = render(<FactKindBadge kind="HYPOTHESIS" />);
    expect(container.querySelector(".italic")).not.toBeNull();
  });

  it("does not italicise a fact", () => {
    const { container } = render(<FactKindBadge kind="FACT" />);
    expect(container.querySelector(".italic")).toBeNull();
  });

  it("says unknown is never treated as favourable", () => {
    expect(factKindTone("UNKNOWN").hint).toMatch(/never treated as favourable/i);
  });
});

describe("HashDisplay", () => {
  const hash = "93aab76619ab78ac4a1482addd20bc8ae70bac3a074bdd2c388fb43d2bcd9f62";

  it("keeps the full value in the DOM even when it renders shortened", () => {
    render(<HashDisplay value={hash} />);
    expect(screen.getByText(new RegExp(hash))).toBeInTheDocument();
  });

  it("renders an em dash rather than an empty string when there is no hash", () => {
    render(<HashDisplay value={null} />);
    expect(screen.getByTitle("No hash recorded")).toBeInTheDocument();
  });
});

describe("RangeValue", () => {
  it("shows low, base, and high together rather than collapsing to one number", () => {
    render(<RangeValue low="305000" base="318000" high="331000" unit="USD" confidence="MEDIUM" />);
    expect(screen.getByText("$305,000")).toBeInTheDocument();
    expect(screen.getByText("$318,000")).toBeInTheDocument();
    expect(screen.getByText("$331,000")).toBeInTheDocument();
  });

  it("announces the full range to a screen reader", () => {
    render(<RangeValue low="1" base="2" high="3" />);
    expect(screen.getByText(/Low 1, base 2, high 3/)).toBeInTheDocument();
  });

  it("renders an unknown value as unestablished, with its reason", () => {
    render(<RangeValue unknownReason="Comp set below the minimum count for this stage." />);
    expect(screen.getByText("Not established")).toBeInTheDocument();
    expect(screen.getByText(/Comp set below the minimum count/)).toBeInTheDocument();
    // Crucially, no number is invented in place of the missing one.
    expect(screen.queryByText(/\$0/)).toBeNull();
  });
});

describe("UnknownValue", () => {
  it("reads as unknown rather than as zero", () => {
    render(<UnknownValue reason="No database is connected." />);
    expect(screen.getByText("unknown")).toBeInTheDocument();
    expect(screen.getByText(/No database is connected/)).toBeInTheDocument();
    expect(screen.queryByText("0")).toBeNull();
  });
});

describe("deal status tone", () => {
  it("marks absorbing and terminal states as critical", () => {
    for (const status of ["DO_NOT_CONTACT", "BLOCKED", "TITLE_FAILED", "MARKET_SUSPENDED"]) {
      expect(dealStatusTone(status)).toBe("critical");
    }
  });

  it("does not mark a normal forward state as critical", () => {
    for (const status of ["NEW", "SOURCED", "UNDERWRITTEN_PRELIM", "CONTRACTED"]) {
      expect(dealStatusTone(status)).not.toBe("critical");
    }
  });
});
