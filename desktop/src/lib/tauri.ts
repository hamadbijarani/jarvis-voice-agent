import { invoke } from "@tauri-apps/api/core";
import { listen } from "@tauri-apps/api/event";

export type Platform = "linux" | "macos" | "windows" | string;

export const getPlatform = () => invoke<Platform>("platform");
export const getBridgeUrl = () => invoke<string>("bridge_url");
export const detectClis = () => invoke<Record<string, boolean>>("detect_clis");
export const openLoginTerminal = () => invoke<void>("open_login_terminal");
export const startSetup = () => invoke<void>("start_setup");
export const resetSetupState = () => invoke<void>("reset_setup_state");

export const onSetupLine = (callback: (line: string) => void) =>
  listen<string>("setup://line", (event) => callback(event.payload));

export const onSetupDone = (callback: () => void) =>
  listen("setup://done", () => callback());
