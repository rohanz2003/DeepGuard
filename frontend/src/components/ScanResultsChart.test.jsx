import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import ScanResultsChart from "./ScanResultsChart";

describe("ScanResultsChart", () => {
  it("shows outcome counts and proportions with clear labels", () => {
    render(
      <ScanResultsChart
        stats={{
          suspicious_results: 4,
          analyzed_results: 5,
          inconclusive_results: 0,
        }}
      />,
    );

    expect(
      screen.getByRole("heading", { name: "Outcome distribution" }),
    ).toBeInTheDocument();
    expect(screen.getByText("5 outcomes")).toBeInTheDocument();

    const review = screen.getByRole("progressbar", {
      name: "Review recommended",
    });
    expect(review).toHaveAttribute("aria-valuenow", "4");
    expect(review).toHaveAttribute("aria-valuetext", "4 of 5 outcomes (80%)");
    expect(within(review.parentElement).getByText("80%")).toBeInTheDocument();

    const lower = screen.getByRole("progressbar", { name: "Lower signal" });
    expect(lower).toHaveAttribute("aria-valuenow", "1");
    expect(lower).toHaveAttribute("aria-valuetext", "1 of 5 outcomes (20%)");

    const inconclusive = screen.getByRole("progressbar", {
      name: "Inconclusive",
    });
    expect(inconclusive).toHaveAttribute("aria-valuenow", "0");
    expect(inconclusive).toHaveAttribute("aria-valuetext", "0 of 5 outcomes (0%)");
  });

  it("shows a clear empty state when there are no outcomes", () => {
    render(<ScanResultsChart stats={{}} />);

    expect(
      screen.getByRole("heading", { name: "No scan outcomes yet" }),
    ).toBeInTheDocument();
    expect(screen.queryByRole("progressbar")).not.toBeInTheDocument();
  });
});
