import { loadViewerIdentity } from "./viewer";
import { OwnerIdentity, type OwnerIdentityVariant } from "./owner-identity";

export interface OwnerIdentityLoaderProps {
  readonly variant: OwnerIdentityVariant;
  readonly signedInAs: string;
  readonly settingsLabel: string;
  readonly fallbackName: string;
}

/** Server slot that resolves the signed-in name without holding up the shell's first paint. */
export async function OwnerIdentityLoader({
  variant,
  signedInAs,
  settingsLabel,
  fallbackName,
}: OwnerIdentityLoaderProps) {
  const viewer = await loadViewerIdentity();

  return (
    <OwnerIdentity
      variant={variant}
      name={viewer?.displayName ?? fallbackName}
      signedInAs={signedInAs}
      settingsLabel={settingsLabel}
    />
  );
}
