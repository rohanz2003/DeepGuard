import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import WorkspaceLayout from "./WorkspaceLayout";

describe("WorkspaceLayout mobile navigation", () => {
  it("closes from its close control or backdrop and restores page scrolling", () => {
    const previousOverflow = document.body.style.overflow;
    render(
      <MemoryRouter>
        <WorkspaceLayout
          user={{ id: "preview", email: "person@example.com" }}
          onSignOut={vi.fn()}
          readOnly
        />
      </MemoryRouter>,
    );

    fireEvent.click(screen.getByRole("button", { name: "Open navigation" }));
    expect(document.body.style.overflow).toBe("hidden");
    expect(document.querySelector(".mobile-nav-open .sidebar")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Dismiss navigation backdrop" }));
    expect(document.body.style.overflow).toBe(previousOverflow);
    expect(document.querySelector(".mobile-nav-open")).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Open navigation" }));
    fireEvent.click(screen.getByRole("button", { name: "Close navigation" }));
    expect(document.body.style.overflow).toBe(previousOverflow);
    expect(document.querySelector(".mobile-nav-open")).not.toBeInTheDocument();
  });
});
