"use client";
import { TACTICAL_VIEW_STYLES } from "@/constants/tactical";


import React from "react";
import { Header, TacticalWorkspace, TacticalOverlays } from "@/components/tactical";
import { ActionErrorBanner } from "./ActionErrorBanner";
import { BackendVersionBanner } from "./BackendVersionBanner";
import { useBackendCompatibility, useDashboardOrchestrator } from "@/hooks";
import { useAppDispatch, useAppSelector } from "@/store";
import { setActionError } from "@/store/slices/uiSlice";
import { DroneDashboardProps } from "@/types";

export const DroneDashboard: React.FC<DroneDashboardProps> = ({ initialTab }) => {
  const {
    activeTab,
    isSidebarCollapsed,
    toggleSidebar,
    handleCaptureSnapshot,
    threatLevel,
    wall,
    viewMode,
    handleViewSelect,
    handleTabChange,
  } = useDashboardOrchestrator(initialTab);
  const backend = useBackendCompatibility();
  const dispatch = useAppDispatch();
  const actionError = useAppSelector(state => state.ui.actionError);

  return (
    <div className={TACTICAL_VIEW_STYLES.DroneDashboard_div_className}>
      {backend.outdated && <BackendVersionBanner backendVersion={backend.backendVersion} expectedVersion={backend.expectedVersion} />}
      {actionError && <ActionErrorBanner message={actionError} onDismiss={() => dispatch(setActionError(""))} />}

      {/* 1. Global Tactical Command Bar */}
      <Header />

      {/* 2. Workspace Body: Left Sidebar + Center Command Viewport */}
      <TacticalWorkspace
        activeTab={activeTab}
        onTabChange={handleTabChange}
        isSidebarCollapsed={isSidebarCollapsed}
        onToggleCollapse={toggleSidebar}
        onOpenWall={wall.openWall}
        threatLevel={threatLevel}
        viewMode={viewMode}
        onViewSelect={handleViewSelect}
        onSnapshotTrigger={handleCaptureSnapshot}
      />

      {/* 3. Tactical Modal & Multi-Camera Overlays */}
      <TacticalOverlays wall={wall} />
    </div>
  );
};

export default DroneDashboard;
