import type { Snapshot } from "../useChain";
import type { Instance } from "../config";
import type { Action } from "../wallet";

export type PageProps = {
  state: Snapshot & { loading: boolean };
  address: string | null;
  instance: Instance;
  busy: boolean;
  canSubmit?: (action: Action) => boolean;
  submit: (fn: Action, args?: string[], send?: bigint) => Promise<void>;
  connect: () => Promise<void>;
  changeInstance: (instance: Instance) => void;
};
