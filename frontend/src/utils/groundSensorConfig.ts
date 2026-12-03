import { GROUND_PHONE_PRESET, GROUND_SENSOR_DEFAULTS, GROUND_WIZARD_UI } from "@/constants/tactical";
import type { GroundSensorConfigState } from "@/types";

export function groundSensorValidity(config: GroundSensorConfigState) {
  const isUsb = isUsbCapture(config);
  const host = Boolean(config.host?.trim());
  const port = Number.isInteger(Number(config.port)) && Number(config.port) >= GROUND_WIZARD_UI.portRange.min && Number(config.port) <= GROUND_WIZARD_UI.portRange.max;
  const streamPath = Boolean(config.streamPath?.trim());
  const usb = !isUsb || Boolean(config.usbDeviceIndex?.trim());
  return { isUsb, host, port, streamPath, usb, valid: isUsb ? usb : host && port && streamPath };
}

export function groundSensorUrl(config: GroundSensorConfigState): string {
  if (groundSensorValidity(config).isUsb) return config.usbDeviceIndex || GROUND_SENSOR_DEFAULTS.usbDeviceIndex;
  const phone = config.deviceCategory === "mobile_phone";
  const port = config.port || (phone ? GROUND_PHONE_PRESET.port : GROUND_SENSOR_DEFAULTS.port);
  const path = config.streamPath.startsWith("/") ? config.streamPath : `/${config.streamPath}`;
  const auth = !phone && config.username
    ? `${encodeURIComponent(config.username)}${config.password ? `:${encodeURIComponent(config.password)}` : ""}@` : "";
  return `${phone ? "http" : "rtsp"}://${auth}${config.host}:${port}${path}`;
}

/** Wizard input styling for a field, by validity. */
export function wizardInputClass(invalid = false): string {
  return `${GROUND_WIZARD_UI.inputClass.base} ${GROUND_WIZARD_UI.inputClass[invalid ? "invalid" : "ok"]}`;
}

export const isUsbCapture = (config: GroundSensorConfigState) =>
  config.connectionType === "wired" && config.wiredSubtype === "usb_direct";

/** Which placeholder set a field uses: a wall camera or a phone. */
export const groundPlaceholderKey = (config: GroundSensorConfigState): "wall" | "phone" =>
  config.deviceCategory === "wall_cctv" ? "wall" : "phone";

/** Plain description of how the sensor sends video, for the review step. */
export function groundReviewMedium(config: GroundSensorConfigState): string {
  const { media } = GROUND_WIZARD_UI.review;
  if (config.deviceCategory !== "wall_cctv") return media.phone;
  return config.connectionType === "wired" ? media.wired : media.wireless;
}
