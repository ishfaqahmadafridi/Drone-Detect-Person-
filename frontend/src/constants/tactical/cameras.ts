import type { TacticalCameraChannel } from "@/types";

export const DEFAULT_RESTRICTED_ZONE: [number, number][] = [];

export const CCTV_CAMERA_CONFIG = {
  id: "CAM-02",
  name: "PERIMETER CCTV SENSOR",
  location: "Sector North Perimeter - Post 03",
  mountHeight: "2.8m Fixed Wall Mount",
  lens: "3.6mm Fixed Focal (110Ãƒâ€šÃ‚Â° FOV)",
  powerSource: "PoE+ 48V (IEEE 802.3at) / Mains",
  powerStatus: "100% STABLE (12.4W Nominal)",
  voltage: "48.2V PoE",
  resolution: "1080p FHD (1920x1080)",
  networkProtocol: "Gigabit LAN / RTSP Link",
  tamperStatus: "ACTIVE (Secure Housing)",
  irNightVision: "Auto IR-Cut Filter (850nm)",
  weatherRating: "IP67 Weatherproof / NEMA 4X",
} as const;

export const PERIMETER_ZOOM_PRESETS = [
  { label: "1.0x Wide", value: 1.0 },
  { label: "2.0x Tactical", value: 2.0 },
  { label: "4.0x Tele", value: 4.0 },
] as const;

export const DEFAULT_AERIAL_MODEL_NAME = "visdrone_person_best.pt";

export const DEFAULT_GROUND_MODEL_NAME = "yolo26n.pt";

export const DEFAULT_AERIAL_ENGINE = "YOLO11n + ByteTrack";

export const DEFAULT_GROUND_ENGINE = "YOLO26n + ByteTrack";

export const DEFAULT_TACTICAL_CAMERAS: readonly TacticalCameraChannel[] = [
  {
    id: "CAM-01",
    channelNum: "CH-01",
    name: "UAV-01 Aerial Gimbal",
    location: "North Airspace - Sector 04",
    deviceType: "drone_uav",
    viewMode: "aerial",
    sourceType: "synthetic",
    status: "ONLINE",
    resolution: "1080p FHD @ 25 FPS",
    ipAddress: "10.10.10.1 (Avionics Link)",
  },
  {
    id: "CAM-02",
    channelNum: "CH-02",
    name: "Gate 01 Perimeter CCTV",
    location: "North Perimeter - Gate 01",
    deviceType: "poe_cctv",
    viewMode: "ground",
    sourceType: "rtsp",
    streamUrl: "rtsp://192.168.1.100:554/live",
    status: "ONLINE",
    resolution: "1080p FHD @ 25 FPS",
    ipAddress: "192.168.1.100:554",
  },
  {
    id: "CAM-03",
    channelNum: "CH-03",
    name: "East Perimeter Fence CCTV",
    location: "Perimeter East - Fence Line",
    deviceType: "poe_cctv",
    viewMode: "ground",
    sourceType: "rtsp",
    streamUrl: "rtsp://192.168.1.101:554/live",
    status: "STANDBY",
    resolution: "1080p FHD @ 25 FPS",
    ipAddress: "192.168.1.101:554",
  },
  {
    id: "CAM-04",
    channelNum: "CH-04",
    name: "South Loading Dock CCTV",
    location: "Loading Dock South - Post 07",
    deviceType: "poe_cctv",
    viewMode: "ground",
    sourceType: "rtsp",
    streamUrl: "rtsp://192.168.1.102:554/live",
    status: "STANDBY",
    resolution: "1080p FHD @ 25 FPS",
    ipAddress: "192.168.1.102:554",
  },
  {
    id: "CAM-05",
    channelNum: "CH-05",
    name: "Mobile Patrol Unit (Pixel 6A)",
    location: "West Perimeter - Mobile Patrol",
    deviceType: "mobile_phone",
    viewMode: "ground",
    sourceType: "rtsp",
    streamUrl: "http://10.10.20.117:8080/video",
    status: "STANDBY",
    resolution: "1080p FHD @ 30 FPS",
    ipAddress: "10.10.20.117:8080",
  },
] as const;

export const DEFAULT_CONNECTED_CAMERA_IDS = ["CAM-01"] as const;
