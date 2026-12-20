import { useCallback } from "react";
import { ACTION_ERROR } from "@/constants/tactical";
import { useAppDispatch } from "@/store";
import { setActionError } from "@/store/slices/uiSlice";

/**
 * Runs an operator action and reports a failure on the dashboard instead of leaving a dead button.
 * Resolves true only when the action completed, so callers never continue on a half-done state.
 */
export function useActionGuard() {
  const dispatch = useAppDispatch();
  return useCallback(async (action: () => Promise<void>, failureMessage: string): Promise<boolean> => {
    try {
      await action();
      dispatch(setActionError(""));
      return true;
    } catch (error) {
      const detail = error instanceof Error && error.message ? error.message : ACTION_ERROR.fallbackDetail;
      dispatch(setActionError(`${failureMessage} ${detail}`));
      return false;
    }
  }, [dispatch]);
}
