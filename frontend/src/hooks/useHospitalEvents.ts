import { useEffect, useRef, useState } from "react";
import { useAuthStore } from "../stores/authStore";
import { API_BASE_URL } from "../api/client";

export interface WsEvent<T = Record<string, unknown>> {
  event_type: string;
  payload: T;
}

export function useHospitalEvents(onEvent?: (event: WsEvent) => void) {
  const accessToken = useAuthStore((s) => s.accessToken);
  const [connected, setConnected] = useState(false);
  const onEventRef = useRef(onEvent);
  onEventRef.current = onEvent;

  useEffect(() => {
    if (!accessToken) return;

    let socket: WebSocket | null = null;
    let retryTimer: ReturnType<typeof setTimeout> | null = null;
    let closedByUs = false;

    const wsBase = API_BASE_URL.replace(/^http/, "ws");

    const connect = () => {
      socket = new WebSocket(`${wsBase}/ws/events?token=${encodeURIComponent(accessToken)}`);

      socket.onopen = () => setConnected(true);
      socket.onclose = () => {
        setConnected(false);
        if (!closedByUs) {
          retryTimer = setTimeout(connect, 3000);
        }
      };
      socket.onerror = () => socket?.close();
      socket.onmessage = (msg) => {
        try {
          const parsed = JSON.parse(msg.data) as WsEvent;
          onEventRef.current?.(parsed);
        } catch {
          // ignore malformed frames
        }
      };
    };

    connect();

    return () => {
      closedByUs = true;
      if (retryTimer) clearTimeout(retryTimer);
      socket?.close();
    };
  }, [accessToken]);

  return { connected };
}
