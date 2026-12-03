import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";
import type { StreamSourceType } from "../index";

// ==========================================
// Ground sensor (wall camera / phone) wizard
// ==========================================
export type GroundDeviceCategory = "wall_cctv" | "mobile_phone";
export type WallCameraConnectionType = "wired" | "wireless";
export type GroundWizardStep = 1 | 2 | 3 | 4;
export type WiredSubtype = "poe_rtsp" | "usb_direct";
export type WirelessSubtype = "wifi_rtsp" | "ap_direct";

export interface GroundSensorConfigState {
  deviceCategory: GroundDeviceCategory;
  connectionType: WallCameraConnectionType;
  wiredSubtype: WiredSubtype;
  wirelessSubtype: WirelessSubtype;
  host: string;
  port: number;
  streamPath: string;
  username: string;
  password: string;
  transportProtocol: "tcp" | "udp";
  usbDeviceIndex: string;
  phoneAppType: "android_ipwebcam" | "ios_livereport";
}

export interface GroundWizardStepIndicatorProps {
  currentStep: GroundWizardStep;
  maxStepReached: GroundWizardStep;
  onStepClick: (step: GroundWizardStep) => void;
}

export interface GroundStep1DeviceProps {
  selectedDevice: GroundDeviceCategory;
  onSelectDevice: (device: GroundDeviceCategory) => void;
  onNext: () => void;
}

export interface GroundStep2UplinkProps {
  deviceCategory: GroundDeviceCategory;
  connectionType: WallCameraConnectionType;
  wiredSubtype: WiredSubtype;
  wirelessSubtype: WirelessSubtype;
  onChangeConnectionType: (type: WallCameraConnectionType) => void;
  onChangeWiredSubtype: (subtype: WiredSubtype) => void;
  onChangeWirelessSubtype: (subtype: WirelessSubtype) => void;
  onBack: () => void;
  onNext: () => void;
}

export interface GroundStep3FormProps {
  config: GroundSensorConfigState;
  onChangeField: <K extends keyof GroundSensorConfigState>(
    field: K,
    value: GroundSensorConfigState[K]
  ) => void;
  onApplyPreset: (preset: Partial<GroundSensorConfigState>) => void;
  onBack: () => void;
  onNext: () => void;
}

export interface StreamLinkProberProps {
  constructedUrl: string;
  sourceType?: StreamSourceType;
  host?: string;
  port?: number;
  streamPath?: string;
  username?: string;
  password?: string;
}

export interface GroundStep4ReviewProps {
  config: GroundSensorConfigState;
  constructedUrl: string;
  onConnect: () => void;
  onBack: () => void;
  isConnecting?: boolean;
}

export interface GroundSensorWizardProps {
  onComplete: (url: string) => void;
  onCancel?: () => void;
}

export interface GroundSensorModalProps {
  isOpen: boolean;
  onClose: () => void;
  onConnect: (url: string) => void;
}

export interface GroundWizardStepOption { number: GroundWizardStep; title: string; }
export interface GroundSensorPreset {
  group: "wired" | "wireless" | "phone";
  label: string;
  config: Partial<GroundSensorConfigState> & { host: string; port: number; streamPath: string };
}
export type GroundPresetPickerProps = Pick<GroundStep3FormProps, "config" | "onApplyPreset">;

/** One selectable card or row in the wizard (device, link type or interface). */
export interface WizardChoice<T extends string> {
  value: T;
  title: string;
  description: string;
  icon: LucideIcon;
}

export interface WizardStepHeaderProps {
  title: string;
  subtitle: string;
}

export interface WizardChoiceCardProps {
  icon: LucideIcon;
  title: string;
  description: string;
  selected: boolean;
  onSelect: () => void;
}

export type WizardSubtypeOptionProps = WizardChoiceCardProps;

export interface WizardNavProps {
  /** Omitted on the first step. */
  onBack?: () => void;
  /** The step's primary action (next / connect). */
  children: ReactNode;
}

export interface WizardNextButtonProps {
  label: string;
  onClick: () => void;
  disabled?: boolean;
}

export interface WizardFieldProps {
  label: string;
  icon?: LucideIcon;
  required?: boolean;
  /** Short tag shown next to the label when the value is invalid. */
  invalidTag?: string;
  /** Help text shown under the input when the value is invalid. */
  error?: string;
  invalid?: boolean;
  wide?: boolean;
  children: ReactNode;
}

export interface WizardValidationBannerProps {
  valid: boolean;
}

export type WallUplinkChoicesProps = Pick<GroundStep2UplinkProps,
  "connectionType" | "wiredSubtype" | "wirelessSubtype" | "onChangeConnectionType" | "onChangeWiredSubtype" | "onChangeWirelessSubtype">;

export interface GroundFieldsProps {
  config: GroundSensorConfigState;
  onChangeField: GroundStep3FormProps["onChangeField"];
}

export interface GroundReviewSummaryProps {
  config: GroundSensorConfigState;
  constructedUrl: string;
}

export interface WizardConnectButtonProps {
  isConnecting: boolean;
  onConnect: () => void;
}
