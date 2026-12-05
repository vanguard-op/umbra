import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { Alert } from "../../components/primitives/alert";
import { Badge } from "../../components/primitives/badge";
import { Button } from "../../components/primitives/button";
import { Dialog } from "../../components/primitives/dialog";
import { TextField } from "../../components/primitives/text-field";

describe("Button", () => {
  it("blocks a second submission and exposes progress while loading", () => {
    render(<Button loading>Save</Button>);

    const button = screen.getByRole("button", { name: "Save" });
    expect(button).toBeDisabled();
    expect(button).toHaveAttribute("aria-busy", "true");
  });

  it("runs its action when enabled", () => {
    const onClick = vi.fn();
    render(<Button onClick={onClick}>Continue</Button>);

    fireEvent.click(screen.getByRole("button", { name: "Continue" }));

    expect(onClick).toHaveBeenCalledTimes(1);
  });
});

describe("TextField", () => {
  it("labels the input and ties an error to it", () => {
    render(<TextField label="Display name" error="Enter a display name." />);

    const input = screen.getByLabelText("Display name");
    expect(input).toHaveAttribute("aria-invalid", "true");
    const message = screen.getByText("Enter a display name.");
    expect(input).toHaveAttribute("aria-describedby", message.id);
  });

  it("uses a hint when there is no error", () => {
    render(<TextField label="Display name" hint="This is the name friends see." />);

    const input = screen.getByLabelText("Display name");
    expect(input).not.toHaveAttribute("aria-invalid");
    const hint = screen.getByText("This is the name friends see.");
    expect(input).toHaveAttribute("aria-describedby", hint.id);
  });

  it("marks a required field without hiding it from assistive technology", () => {
    render(<TextField label="Email" required />);

    expect(screen.getByLabelText(/Email/)).toBeRequired();
  });
});

describe("Alert and Badge", () => {
  it("announces a danger alert immediately and a status politely", () => {
    const { rerender } = render(
      <Alert tone="danger" title="Could not save">
        Try again.
      </Alert>,
    );
    expect(screen.getByRole("alert")).toHaveTextContent("Could not save");

    rerender(
      <Alert tone="success" title="Saved">
        Done.
      </Alert>,
    );
    expect(screen.getByRole("status")).toHaveTextContent("Saved");
  });

  it("renders badge text so colour is never the only meaning", () => {
    render(
      <Badge tone="success" icon={<span />}>
        Consent granted
      </Badge>,
    );

    expect(screen.getByText("Consent granted")).toBeVisible();
  });
});

describe("Dialog", () => {
  it("opens and closes with the native dialog element", () => {
    const onClose = vi.fn();
    const { rerender } = render(
      <Dialog open onClose={onClose} title="Withdraw consent">
        This ends agent contact.
      </Dialog>,
    );

    expect(screen.getByRole("dialog", { name: "Withdraw consent" })).toBeVisible();

    rerender(
      <Dialog open={false} onClose={onClose} title="Withdraw consent">
        This ends agent contact.
      </Dialog>,
    );
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  it("centres itself so a call site needs no margin workaround", () => {
    render(<Dialog open onClose={vi.fn()} title="Withdraw consent" />);

    const dialog = screen.getByRole("dialog", { name: "Withdraw consent" });
    expect(dialog.className.split(" ")).toContain("m-auto");
  });
});
