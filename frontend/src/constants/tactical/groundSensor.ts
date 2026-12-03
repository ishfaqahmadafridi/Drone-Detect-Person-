import type { GroundSensorConfigState, GroundSensorPreset } from "@/types";

export const GROUND_SENSOR_DEFAULTS: GroundSensorConfigState = {
  deviceCategory: "wall_cctv", connectionType: "wired", wiredSubtype: "poe_rtsp",
  wirelessSubtype: "wifi_rtsp", host: process.env.NEXT_PUBLIC_CCTV_HOST || "192.168.1.100",
  port: 554, streamPath: "/live", username: "admin", password: "",
  transportProtocol: "tcp", usbDeviceIndex: "/dev/video0", phoneAppType: "android_ipwebcam",
};

export const GROUND_PHONE_PRESET = {
  host: process.env.NEXT_PUBLIC_PHONE_CAMERA_HOST || "10.10.20.117",
  port: 8080, streamPath: "/video", username: "", password: "",
};

export const GROUND_WIFI_PRESET = { host: "192.168.1.150", port: 8554 };

export const GROUND_SENSOR_PRESETS: readonly GroundSensorPreset[] = [
  { group: "wired", label: "CAM-02 (Main Wall)", config: { host: GROUND_SENSOR_DEFAULTS.host, port: GROUND_SENSOR_DEFAULTS.port, streamPath: GROUND_SENSOR_DEFAULTS.streamPath, username: GROUND_SENSOR_DEFAULTS.username, password: "", transportProtocol: "tcp" } },
  { group: "wired", label: "CAM-03 (Perimeter North)", config: { host: "192.168.1.101", port: 554, streamPath: "/ch1", username: "admin", password: "", transportProtocol: "tcp" } },
  { group: "wireless", label: "Wi-Fi camera (Gate West)", config: { ...GROUND_WIFI_PRESET, streamPath: "/live", username: "admin", password: "", transportProtocol: "tcp" } },
  { group: "wireless", label: "Wi-Fi camera (South Guard)", config: { host: "192.168.1.151", port: 8554, streamPath: "/live", username: "admin", password: "", transportProtocol: "tcp" } },
  { group: "phone", label: "Android IP Webcam", config: GROUND_PHONE_PRESET },
];

export const GROUND_PRESET_STYLES = {
  panel: "flex flex-col gap-2 p-3 rounded-xl bg-slate-950 border border-slate-700/60",
  title: "font-mono-code text-xs text-slate-400 font-semibold",
  grid: "grid grid-cols-2 gap-2 text-xs font-mono-code",
  button: "p-2 rounded-lg border text-left cursor-pointer transition-all",
  selected: "border-blue-500/70 bg-blue-600/20 text-slate-50 shadow-sm font-semibold",
  idle: "border-slate-700/80 bg-slate-900/60 hover:bg-slate-800 text-slate-200",
  label: "font-bold block",
  description: "text-xs block truncate",
} as const;
