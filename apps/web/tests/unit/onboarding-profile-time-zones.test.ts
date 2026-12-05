import { describe, expect, it } from "vitest";

import {
  DEFAULT_TIME_ZONE,
  isValidTimeZone,
  timeZoneOptions,
} from "../../app/(onboarding)/onboarding/profile/time-zones";

describe("Profile Setup time zones (Screen 4, User.timeZone)", () => {
  it("puts the contract default first", () => {
    const options = timeZoneOptions();
    expect(options[0]).toBe(DEFAULT_TIME_ZONE);
    expect(options).toContain("Europe/Berlin");
  });

  it("keeps the account's stored zone even when the runtime list omits it", () => {
    expect(timeZoneOptions("Europe/Berlin")).toContain("Europe/Berlin");
    expect(timeZoneOptions("Etc/UTC")).toEqual(
      expect.arrayContaining(["Etc/UTC", "Europe/Berlin"]),
    );
  });

  it("accepts a valid IANA identifier and rejects an unknown or malformed one", () => {
    expect(isValidTimeZone("Etc/UTC")).toBe(true);
    expect(isValidTimeZone("America/Argentina/Buenos_Aires")).toBe(true);
    expect(isValidTimeZone("Mars/Olympus_Mons")).toBe(false);
    expect(isValidTimeZone("")).toBe(false);
    expect(isValidTimeZone("Europe/Berlin;drop")).toBe(false);
  });
});
