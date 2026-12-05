import { act, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it } from "vitest";

import { ConnectionNotice } from "../../app/(owner)/home/connection-notice";

let online = true;

beforeEach(() => {
  online = true;
  Object.defineProperty(window.navigator, "onLine", {
    configurable: true,
    get: () => online,
  });
});

afterEach(() => {
  Reflect.deleteProperty(window.navigator, "onLine");
});

describe("ConnectionNotice", () => {
  it("stays quiet online and shows the stale-data notice when the connection drops", () => {
    render(<ConnectionNotice title="You are offline" body="Showing the last list." />);

    expect(screen.queryByText("You are offline")).toBeNull();

    online = false;
    act(() => {
      window.dispatchEvent(new Event("offline"));
    });

    expect(screen.getByText("You are offline")).toBeVisible();
    expect(screen.getByText("Showing the last list.")).toBeVisible();

    online = true;
    act(() => {
      window.dispatchEvent(new Event("online"));
    });

    expect(screen.queryByText("You are offline")).toBeNull();
  });
});
