import { API_CONTRACT } from "@/constants/tactical";
import type { BackendVersionBannerProps } from "@/types";

export function BackendVersionBanner({ backendVersion, expectedVersion }: BackendVersionBannerProps) {
  return (
    <div role="alert" className={API_CONTRACT.bannerClass}>
      <strong>{API_CONTRACT.title}</strong>
      <span>Running {backendVersion === null ? API_CONTRACT.unknownVersion : `version ${backendVersion}`}, this app needs version {expectedVersion}.</span>
      <span>{API_CONTRACT.restartHint}</span>
    </div>
  );
}
