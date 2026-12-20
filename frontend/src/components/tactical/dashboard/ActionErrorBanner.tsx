import { ACTION_ERROR } from "@/constants/tactical";
import type { ActionErrorBannerProps } from "@/types";

export function ActionErrorBanner({ message, onDismiss }: ActionErrorBannerProps) {
  return (
    <div role="alert" className={ACTION_ERROR.bannerClass}>
      <span>{message}</span>
      <button type="button" onClick={onDismiss} className={ACTION_ERROR.dismissClass}>{ACTION_ERROR.dismissLabel}</button>
    </div>
  );
}
