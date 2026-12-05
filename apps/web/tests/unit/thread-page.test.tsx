import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const navigation = vi.hoisted(() => {
  class RedirectSignal extends Error {
    readonly destination: string;

    constructor(destination: string) {
      super(destination);
      this.destination = destination;
    }
  }

  return {
    RedirectSignal,
    redirect: vi.fn((destination: string): never => {
      throw new RedirectSignal(destination);
    }),
  };
});

const getSessionApi = vi.hoisted(() => vi.fn());

const actions = vi.hoisted(() => ({
  sendThreadMessage: vi.fn(),
  setThreadPaused: vi.fn(),
  takeOverThread: vi.fn(),
  submitThreadReport: vi.fn(),
  withdrawThreadConsent: vi.fn(),
  decideThreadApproval: vi.fn(),
}));

vi.mock("next/navigation", () => ({ redirect: navigation.redirect }));
vi.mock("../../lib/api/server", () => ({ getSessionApi }));
vi.mock("../../app/(owner)/threads/[threadId]/actions", () => actions);

import ThreadPage from "../../app/(owner)/threads/[threadId]/page";
import { TelemetryProvider } from "../../lib/telemetry";

const AT = "2025-12-05T10:00:00.000Z";
const DANA = { id: "u1", displayName: "Dana Whitfield" };
const JONAS = { id: "u2", displayName: "Jonas Weber" };

const THREAD = {
  thread: {
    id: "t1",
    kind: "shadow_shadow",
    status: "active",
    disclosureState: "acknowledged",
    createdAt: AT,
    lastMessageAt: AT,
  },
  participants: [
    { id: "p1", threadId: "t1", userId: "u1", role: "owner", joinedAt: AT },
    { id: "p2", threadId: "t1", userId: "u2", role: "recipient", joinedAt: AT },
  ],
  users: [DANA, JONAS],
  shadows: [
    {
      id: "s1",
      userId: "u1",
      name: "Dana's shadow",
      tone: "warm",
      status: "active",
      modelVersion: "test-model",
      createdAt: AT,
    },
    {
      id: "s2",
      userId: "u2",
      name: "Jonas's shadow",
      tone: "plain",
      status: "active",
      modelVersion: "test-model",
      createdAt: AT,
    },
  ],
};

const MESSAGE = {
  id: "m1",
  threadId: "t1",
  senderType: "shadow",
  senderShadowId: "s2",
  body: "Saturday at 7 works for me.",
  disclosureLabel: "Jonas's shadow",
  status: "delivered",
  createdAt: AT,
};

const ACTION = {
  id: "a1",
  threadId: "t1",
  actorShadowId: "s1",
  ownerUserId: "u1",
  category: "scheduling",
  targetService: "calendar",
  description: "Book a table for two on Saturday at 7:00 PM.",
  riskLevel: "medium",
  status: "proposed",
  reversible: true,
  costCents: 1250,
  createdAt: AT,
};

const APPROVAL = {
  approval: {
    id: "ap1",
    actionId: "a1",
    ownerUserId: "u1",
    status: "pending",
    createdAt: AT,
    expiresAt: "2025-12-06T10:00:00.000Z",
  },
  action: ACTION,
};

const FRIENDSHIP = {
  id: "f1",
  requesterId: "u1",
  addresseeId: "u2",
  status: "accepted",
  shadowConsent: "persistent",
  createdAt: AT,
};

const USER = {
  ...DANA,
  email: "dana@example.com",
  locale: "en-US",
  timeZone: "Europe/Berlin",
  role: "user",
  status: "active",
  createdAt: AT,
};

function signedIn(call: ReturnType<typeof vi.fn>): void {
  getSessionApi.mockResolvedValue({
    client: { call },
    session: {
      accessToken: "access-token",
      refreshToken: "refresh-token",
      accessTokenExpiresAt: "2026-12-05T01:00:00.000Z",
      refreshTokenExpiresAt: "2027-01-04T00:00:00.000Z",
    },
  });
}

function successfulOperation(operation: string): unknown {
  switch (operation) {
    case "getThread":
      return { ok: true, data: THREAD };
    case "listMessages":
      return { ok: true, data: { items: [MESSAGE], nextCursor: null } };
    case "listApprovals":
      return { ok: true, data: { items: [APPROVAL], nextCursor: null } };
    case "listFriendships":
      return {
        ok: true,
        data: {
          items: [{ friendship: FRIENDSHIP, counterpart: JONAS }],
          nextCursor: null,
        },
      };
    case "getCurrentUser":
      return { ok: true, data: USER };
    default:
      throw new Error(`Unexpected operation ${operation}`);
  }
}

function successCall(): ReturnType<typeof vi.fn> {
  return vi.fn(async (operation: string) => successfulOperation(operation));
}

function pageElement() {
  return ThreadPage({ params: Promise.resolve({ threadId: "t1" }) });
}

const transport = {
  send() {
    // The page test only asserts data projection; event payloads are covered by the screen tests.
  },
  sendError() {
    // No client error is reported by these paths.
  },
};

beforeEach(() => {
  navigation.redirect.mockClear();
  getSessionApi.mockReset();
  for (const mock of Object.values(actions)) mock.mockReset();
});

describe("ThreadPage", () => {
  it("reads the thread, its history, pending approval, friendship, and owner projection", async () => {
    const call = successCall();
    signedIn(call);

    const page = await pageElement();
    render(
      <TelemetryProvider consent identity={{ user_id: "u1" }} transport={transport}>
        {page}
      </TelemetryProvider>,
    );

    expect(call).toHaveBeenCalledWith("getThread", { path: { threadId: "t1" } });
    expect(call).toHaveBeenCalledWith("listMessages", {
      path: { threadId: "t1" },
      query: { limit: 50 },
    });
    expect(call).toHaveBeenCalledWith("listApprovals", { query: { status: "pending" } });
    expect(call).toHaveBeenCalledWith("listFriendships", { query: { status: "accepted" } });
    expect(call).toHaveBeenCalledWith("getCurrentUser");

    expect(screen.getByRole("heading", { level: 1, name: "Jonas Weber" })).toBeVisible();
    expect(screen.getByText(MESSAGE.body)).toBeVisible();
    expect(screen.getByText(ACTION.description)).toBeVisible();
    expect(
      screen.getByText(/between Dana Whitfield's shadow and Jonas Weber's shadow/),
    ).toBeVisible();
  });

  it("projects a held message and the self-harm crisis state from the message read", async () => {
    const heldMessage = {
      ...MESSAGE,
      id: "m-held",
      senderShadowId: "s1",
      disclosureLabel: "Dana's shadow",
      body: "I have been thinking about hurting myself.",
      status: "held",
    };
    const hold = {
      id: "h1",
      messageId: "m-held",
      category: "self_harm",
      severity: 0.82,
      reason: "The message describes self-harm intent.",
      status: "held",
      reviewedByUserId: "staff-1",
      createdAt: AT,
    };

    const call = vi.fn(async (operation: string) => {
      if (operation === "getThread") {
        return { ok: true, data: { ...THREAD, thread: { ...THREAD.thread, status: "paused" } } };
      }
      if (operation === "listMessages") {
        return { ok: true, data: { items: [{ message: heldMessage, hold }], nextCursor: null } };
      }
      return successfulOperation(operation);
    });
    signedIn(call);

    const page = await pageElement();
    render(
      <TelemetryProvider consent identity={{ user_id: "u1" }} transport={transport}>
        {page}
      </TelemetryProvider>,
    );

    expect(screen.getByText("This thread is paused")).toBeVisible();
    expect(screen.getByText("This message is held for review")).toBeVisible();
    expect(screen.getByText("Self-harm risk")).toBeVisible();
    expect(screen.getByText("82%")).toBeVisible();
    expect(screen.getByText("The message describes self-harm intent.")).toBeVisible();
    expect(screen.getByText("If you or someone else is in danger")).toBeVisible();
    expect(screen.queryByText("staff-1")).toBeNull();
  });

  it("shows the inline error with retry and Conversations when the thread is gone", async () => {
    signedIn(
      vi.fn(async (operation: string) => {
        if (operation === "getThread") {
          return { ok: false, failure: { code: "not_found", status: 404 } };
        }
        return { ok: true, data: { items: [], nextCursor: null } };
      }),
    );

    const page = await pageElement();
    render(
      <TelemetryProvider consent identity={{ user_id: "u1" }} transport={transport}>
        {page}
      </TelemetryProvider>,
    );

    expect(screen.getByRole("heading", { name: "This conversation is not available" })).toBeVisible();
    expect(screen.getByRole("link", { name: "Try again" })).toHaveAttribute("href", "/threads/t1");
    expect(screen.getByRole("link", { name: "Back to conversations" })).toHaveAttribute(
      "href",
      "/threads",
    );
  });

  it("offers sign-in when the owner projection is unauthenticated", async () => {
    const call = vi.fn(async (operation: string) => {
      if (operation === "getCurrentUser") {
        return { ok: false, failure: { code: "unauthenticated", status: 401 } };
      }
      return successfulOperation(operation);
    });
    signedIn(call);

    const page = await pageElement();
    render(
      <TelemetryProvider consent identity={{ user_id: "u1" }} transport={transport}>
        {page}
      </TelemetryProvider>,
    );

    expect(screen.getByRole("heading", { name: "Your session ended" })).toBeVisible();
    expect(screen.getByRole("link", { name: "Sign in again" })).toHaveAttribute(
      "href",
      "/welcome?next=%2Fthreads%2Ft1",
    );
  });

  it("redirects a request without a session to Welcome", async () => {
    getSessionApi.mockResolvedValue(null);

    await expect(pageElement()).rejects.toBeInstanceOf(navigation.RedirectSignal);
    expect(navigation.redirect).toHaveBeenCalledWith("/welcome");
  });
});
