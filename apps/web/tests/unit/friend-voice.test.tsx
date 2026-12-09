import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { FriendVoiceSheet } from "../../app/(owner)/friends/friend-voice-sheet";
import { FriendsView, type FriendRowView } from "../../app/(owner)/friends/friends-view";
import { DEFAULT_VOICE, type VoiceSettings } from "../../lib/voice/model";
import { stubDialogs } from "./dialog-polyfill";

const saveVoice = vi.hoisted(() => vi.fn());
const removeVoice = vi.hoisted(() => vi.fn());
const previewVoice = vi.hoisted(() => vi.fn());
const revoke = vi.hoisted(() => vi.fn());
const dispatch = vi.hoisted(() => vi.fn());

vi.mock("../../lib/telemetry", () => ({
  useTelemetry: () => ({
    dispatch,
    setConsent: vi.fn(),
    identify: vi.fn(),
    reportError: vi.fn(),
  }),
}));

vi.mock("next/link", () => ({
  default: ({
    href,
    children,
    ...rest
  }: { href: string; children: React.ReactNode } & Record<string, unknown>) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ refresh: vi.fn(), push: vi.fn() }),
}));

vi.mock("../../app/(owner)/friends/actions", () => ({
  decideFriendshipAction: vi.fn(),
  createInviteAction: vi.fn(),
  updateFriendshipConsentAction: vi.fn(),
  revokeFriendshipAction: revoke,
  blockFriendAction: vi.fn(),
  unblockFriendAction: vi.fn(),
}));

vi.mock("../../app/(owner)/friends/voice-actions", () => ({
  saveFriendshipVoiceAction: saveVoice,
  removeFriendshipVoiceAction: removeVoice,
  previewFriendshipVoiceAction: previewVoice,
}));

const WARM: VoiceSettings = {
  tone: "warm",
  formality: "casual",
  replyLength: "brief",
  emojiUse: "sparing",
};

function renderSheet(
  options: {
    initial?: VoiceSettings | null;
    shadowVoice?: VoiceSettings;
    onSaved?: (result: unknown) => void;
  } = {},
) {
  return render(
    <FriendVoiceSheet
      friendshipId="friendship-1"
      name="Mira Chen"
      initial={options.initial === undefined ? WARM : options.initial}
      shadowVoice={options.shadowVoice ?? DEFAULT_VOICE}
      open
      onClose={vi.fn()}
      onSaved={options.onSaved ?? vi.fn()}
    />,
  );
}

function choice(legend: string, label: string): HTMLElement {
  return within(screen.getByRole("dialog")).getByRole("group", { name: legend });
}

function pick(legend: string, label: string): void {
  fireEvent.click(
    within(choice(legend, label)).getByRole("radio", { name: label }),
  );
}

beforeEach(() => {
  stubDialogs();
  dispatch.mockReset();
  saveVoice.mockReset().mockResolvedValue({ ok: true, voice: {} });
  removeVoice.mockReset().mockResolvedValue({ ok: true });
  previewVoice
    .mockReset()
    .mockResolvedValue({ ok: true, text: "Saturday works for me.", generated: false });
});

// Screen 9 -> Friend voice sheet (FEAT-013).
describe("friend voice sheet", () => {
  it("starts on the override that is set for this friend", async () => {
    renderSheet();

    expect(
      screen.getByRole("heading", { name: "Voice for Mira Chen" }),
    ).toBeInTheDocument();
    expect(
      await screen.findByText(/Example reply, written for these settings/u),
    ).toBeInTheDocument();
    expect(
      within(screen.getByRole("group", { name: "Tone" })).getByRole("radio", {
        name: "Warm",
      }),
    ).toBeChecked();
    expect(screen.getByRole("button", { name: "Use my default" })).toBeInTheDocument();
    expect(previewVoice).toHaveBeenCalledWith(WARM);
  });

  it("shows the shadow voice and no removal when the friend inherits", async () => {
    renderSheet({ initial: null });

    expect(screen.queryByRole("button", { name: "Use my default" })).not.toBeInTheDocument();
    expect(
      screen.getByText(/Saving sets a voice for this friend only/u),
    ).toBeInTheDocument();
    expect(
      within(screen.getByRole("group", { name: "Tone" })).getByRole("radio", {
        name: "Plain",
      }),
    ).toBeChecked();
  });

  it("updates the preview as the owner changes a choice", async () => {
    renderSheet({ initial: null });
    await screen.findByText(/Example reply, written for these settings/u);

    pick("Tone", "Formal");

    await waitFor(() => {
      expect(previewVoice).toHaveBeenLastCalledWith({ ...DEFAULT_VOICE, tone: "formal" });
    });
    expect(await screen.findByText(/Saturday is suitable/u)).toBeInTheDocument();
  });

  it("saves every choice and reports the saved voice", async () => {
    const onSaved = vi.fn();
    renderSheet({ initial: null, onSaved });
    await screen.findByText(/Example reply, written for these settings/u);

    pick("Tone", "Warm");
    pick("Formality", "Casual");
    pick("Reply length", "Brief");
    pick("Emoji", "Never");
    fireEvent.click(screen.getByRole("button", { name: "Save voice" }));

    await waitFor(() => {
      expect(saveVoice).toHaveBeenCalledWith({
        friendshipId: "friendship-1",
        voice: { tone: "warm", formality: "casual", replyLength: "brief", emojiUse: "never" },
      });
    });
    expect(onSaved).toHaveBeenCalledWith({
      voice: { tone: "warm", formality: "casual", replyLength: "brief", emojiUse: "never" },
      removed: false,
    });
  });

  it("removes the override and returns the friend to the shadow voice", async () => {
    const onSaved = vi.fn();
    renderSheet({ onSaved });

    fireEvent.click(screen.getByRole("button", { name: "Use my default" }));

    await waitFor(() => {
      expect(removeVoice).toHaveBeenCalledWith({ friendshipId: "friendship-1" });
    });
    expect(onSaved).toHaveBeenCalledWith({ voice: DEFAULT_VOICE, removed: true });
  });

  it("keeps the sheet open with the chosen values when a save fails", async () => {
    saveVoice.mockResolvedValue({ ok: false, code: "offline" });
    const onSaved = vi.fn();
    renderSheet({ initial: null, onSaved });
    await screen.findByText(/Example reply, written for these settings/u);

    pick("Tone", "Formal");
    fireEvent.click(screen.getByRole("button", { name: "Save voice" }));

    expect(
      await screen.findByText("You're offline. Try again when you reconnect."),
    ).toBeInTheDocument();
    expect(onSaved).not.toHaveBeenCalled();
    expect(
      within(screen.getByRole("group", { name: "Tone" })).getByRole("radio", {
        name: "Formal",
      }),
    ).toBeChecked();
  });

  it("keeps the sheet open with the previous values when a removal fails", async () => {
    removeVoice.mockResolvedValue({ ok: false, code: "error" });
    const onSaved = vi.fn();
    renderSheet({ onSaved });

    fireEvent.click(screen.getByRole("button", { name: "Use my default" }));

    expect(
      await screen.findByText("The voice did not save. Nothing changed."),
    ).toBeInTheDocument();
    expect(onSaved).not.toHaveBeenCalled();
  });
});

function friendRow(overrides: Partial<FriendRowView> = {}): FriendRowView {
  return {
    id: "friendship-1",
    userId: "them",
    name: "Mira Chen",
    initials: "MC",
    consent: "persistent" as const,
    consentLabel: "Persistent consent",
    consentDetail: "Shadows keep talking until you withdraw.",
    connectedLabel: "Connected Nov 20",
    canChangeConsent: true,
    voice: null,
    ...overrides,
  };
}

function renderFriends(friends: FriendRowView[]) {
  return render(
    <FriendsView
      friends={friends}
      shadowVoice={DEFAULT_VOICE}
      groups={[]}
      pendingCount={0}
      friendsError={false}
      groupsError={false}
      onCreateGroup={vi.fn()}
    />,
  );
}

// Screen 9 -> Friend row voice badge, friend menu Voice, EVT-038.
describe("friends voice controls", () => {
  it("shows a badge naming the preset only when an override is set", () => {
    renderFriends([
      friendRow(),
      friendRow({ id: "friendship-2", name: "Ravi Menon", voice: WARM }),
    ]);

    expect(screen.getByText("Warm voice")).toBeInTheDocument();
    expect(screen.getAllByText("Warm voice")).toHaveLength(1);
  });

  it("opens the friend voice sheet from the friend menu and emits EVT-038 on save", async () => {
    renderFriends([friendRow({ voice: WARM })]);

    fireEvent.click(screen.getByRole("button", { name: "Options for Mira Chen" }));
    fireEvent.click(screen.getByRole("menuitem", { name: "Voice" }));

    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).getByRole("heading", { name: "Voice for Mira Chen" })).toBeInTheDocument();

    fireEvent.click(
      within(within(dialog).getByRole("group", { name: "Tone" })).getByRole("radio", {
        name: "Formal",
      }),
    );
    fireEvent.click(within(dialog).getByRole("button", { name: "Save voice" }));

    await waitFor(() => {
      expect(dispatch).toHaveBeenCalledWith("voice_updated", {
        scope: "friendship",
        tone: "formal",
      });
    });
    expect(
      await screen.findByText("Mira Chen now hears your formal voice."),
    ).toBeInTheDocument();
  });

  it("emits EVT-038 with the shadow tone when the override is removed", async () => {
    renderFriends([friendRow({ voice: WARM })]);

    fireEvent.click(screen.getByRole("button", { name: "Options for Mira Chen" }));
    fireEvent.click(screen.getByRole("menuitem", { name: "Voice" }));
    fireEvent.click(await screen.findByRole("button", { name: "Use my default" }));

    await waitFor(() => {
      expect(dispatch).toHaveBeenCalledWith("voice_updated", {
        scope: "friendship",
        tone: "plain",
      });
    });
    expect(
      await screen.findByText("Mira Chen is back to your shadow voice."),
    ).toBeInTheDocument();
  });
});

// The default export is the same implementation the friends screen opens.
