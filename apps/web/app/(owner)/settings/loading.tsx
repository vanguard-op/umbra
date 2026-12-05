import { SettingsSkeleton } from "../settings/skeletons";

/** Route-level fallback for the Settings read; the screen's own skeleton owns the shape. */
export default function SettingsLoading() {
  return <SettingsSkeleton />;
}
