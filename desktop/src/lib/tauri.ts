import { invoke } from "@tauri-apps/api/core";
import { listen } from "@tauri-apps/api/event";

export type Platform = "linux" | "macos" | "windows" | string;

export interface AgentInfo {
  id: string;
  name: string;
  binary: string;
  detected: boolean;
  login: string[];
  login_hint: string;
  acp: boolean;
}

export const getPlatform = () => invoke<Platform>("platform");
export const getBridgeUrl = () => invoke<string>("bridge_url");
export const listAgents = () => invoke<AgentInfo[]>("list_agents");
export const defaultAgent = () => invoke<string>("default_agent");
export const openLoginTerminal = (agentId: string) =>
  invoke<void>("open_login_terminal", { agentId });
export const startSetup = (agentId: string) =>
  invoke<void>("start_setup", { agentId });
export const resetSetupState = () => invoke<void>("reset_setup_state");

export const onSetupLine = (callback: (line: string) => void) =>
  listen<string>("setup://line", (event) => callback(event.payload));

export const onSetupDone = (callback: () => void) =>
  listen("setup://done", () => callback());
