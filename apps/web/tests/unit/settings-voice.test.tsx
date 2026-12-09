import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { VoiceSection } from "../../app/(owner)/settings/voice-section";
import { shadowView } from "./settings-fixtures";

const save = vi.fn();
const preview = vi.fn();

function renderVoice(
  options: {
    shadow?: ReturnType<typeof shadowView> | null;
    loadFailed?: boolean;
    online?: boolean;
  } = {},
) {
  const shadow = options.shadow === undefined ? shadowView() : options.shadow;
  return render(
    <VoiceSection
      shadow={shadow}
      online={options.online ?? true}
      {...(options.loadFailed === undefined ? {} : { loadFailed: options.loadFailed })}
      onPreview={preview}
      onSave={save}
    />,
  );
}

/** One radio option inside its own group, so "Formal" never matches the tone preset by accident. */
function choice(legend: string, label: string): HTMLElement {
  return within(screen.getByRole("group", { name: legend })).getByRole("radio", {
    name: label,
  });
}

beforeEach(() => {
  save.mockReset().mockResolvedValue({ ok: true });
  // The gateway answers a static example with `generated: false`, which is the shipped state.
  preview.mockReset().mockResolvedValue({
    ok: true,
    text: "Saturday works for me.",
    generated: false,
  });
});

afterEach(() => {
  vi.restoreAllMocks();
});

// Screen 18 -> Shadow voice section, FEAT-013.
describe("settings shadow voice", () => {
  it("shows the four voice choices with the sample beside them", async () => {
    renderVoice();

    expect(screen.getByRole("heading", { name: "Shadow voice", level: 2 })).toBeInTheDocument();
    for (const legend of ["Tone", "Formality", "Reply length", "Emoji"]) {
      expect(screen.getByRole("group", { name: legend })).toBeInTheDocument();
    }
    expect(await screen.findByText(/Example reply, written for these settings/u)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Save voice" })).toBeEnabled();
  });

  it("updates the preview when the owner changes any choice", async () => {
    renderVoice();
    await screen.findByText(/Example reply, written for these settings/u);

    fireEvent.click(choice("Tone", "Formal"));

    await waitFor(() => {
      expect(preview).toHaveBeenLastCalledWith(
        expect.objectContaining({ tone: "formal" }),
      );
    });
    expect(await screen.findByText(/Saturday is suitable/u)).toBeInTheDocument();

    fireEvent.click(choice("Reply length", "Brief"));
    expect(await screen.findByText(/^Saturday is suitable\./u)).toBeInTheDocument();

    fireEvent.click(choice("Emoji", "Often"));
    expect(await screen.findByText(/🎉/u)).toBeInTheDocument();
  });

  it("shows a generated sample as generated", async () => {
    preview.mockResolvedValue({ ok: true, text: "Generated sample.", generated: true });
    renderVoice();

    expect(await screen.findByText("Generated sample.")).toBeInTheDocument();
    expect(
      screen.getByText("Generated with your shadow's current model."),
    ).toBeInTheDocument();
  });

  it("falls back to the written sample when the model cannot answer", async () => {
    preview.mockRejectedValue(new Error("offline"));
    renderVoice();

    expect(await screen.findByText(/Saturday works for me/u)).toBeInTheDocument();
    expect(
      screen.getByText("Example reply, written for these settings. Not generated."),
    ).toBeInTheDocument();
  });

  it("saves the four chosen values together", async () => {
    renderVoice();
    await screen.findByText(/Example reply, written for these settings/u);

    fireEvent.click(choice("Tone", "Warm"));
    fireEvent.click(choice("Formality", "Casual"));
    fireEvent.click(choice("Reply length", "Detailed"));
    fireEvent.click(choice("Emoji", "Never"));
    fireEvent.click(screen.getByRole("button", { name: "Save voice" }));

    await waitFor(() => {
      expect(save).toHaveBeenCalledWith({
        tone: "warm",
        formality: "casual",
        replyLength: "detailed",
        emojiUse: "never",
      });
    });
    expect(await screen.findByText(/Voice saved/u)).toBeInTheDocument();
  });

  it("keeps the owner's choices when the save fails", async () => {
    save.mockResolvedValue({ ok: false, code: "server_error" });
    renderVoice();
    await screen.findByText(/Example reply, written for these settings/u);

    fireEvent.click(choice("Tone", "Formal"));
    fireEvent.click(screen.getByRole("button", { name: "Save voice" }));

    expect(await screen.findByText("Your voice could not be saved.")).toBeInTheDocument();
    expect(screen.getByText("Nothing changed. Your choices are still here.")).toBeInTheDocument();
    expect(choice("Tone", "Formal")).toBeChecked();
  });

  it("disables the save while the write is in flight", async () => {
    let resolve: (value: { ok: true }) => void = () => undefined;
    save.mockImplementation(
      () =>
        new Promise<{ ok: true }>((settle) => {
          resolve = settle;
        }),
    );
    renderVoice();
    await screen.findByText(/Example reply, written for these settings/u);

    fireEvent.click(screen.getByRole("button", { name: "Save voice" }));

    const pending = await screen.findByRole("button", { name: "Saving voice" });
    expect(pending).toBeDisabled();
    expect(choice("Tone", "Plain")).toBeDisabled();

    resolve({ ok: true });
    await waitFor(() => {
      expect(screen.getByRole("button", { name: "Save voice" })).toBeEnabled();
    });
  });

  it("blocks the save while offline and says why", async () => {
    renderVoice({ online: false });
    await screen.findByText(/Example reply, written for these settings/u);

    expect(screen.getByRole("button", { name: "Save voice" })).toBeDisabled();
    expect(screen.getByText("Connect to save your voice.")).toBeInTheDocument();
  });

  it("offers a retry when the shadow voice cannot be read", () => {
    renderVoice({ shadow: null, loadFailed: true });

    const alert = screen.getByRole("alert");
    expect(alert.textContent).toContain("Your shadow's voice could not load.");
    expect(within(alert).getByRole("link", { name: "Try again" })).toHaveAttribute(
      "href",
      "/settings",
    );
    expect(screen.queryByRole("button", { name: "Save voice" })).not.toBeInTheDocument();
  });
});