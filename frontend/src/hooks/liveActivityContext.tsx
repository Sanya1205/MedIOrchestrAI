import { createContext, useContext } from "react";

export interface LiveActivityItem {
  id: string;
  event_type: string;
  payload: Record<string, unknown>;
  at: string;
}

export const LiveActivityContext = createContext<LiveActivityItem[]>([]);

export function useLiveActivity() {
  return useContext(LiveActivityContext);
}
