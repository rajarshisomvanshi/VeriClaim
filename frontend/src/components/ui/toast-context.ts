import { createContext, useContext } from "react";

export type Tone = "success" | "error" | "info";
export type ShowToast = (tone: Tone, title: string, message?: string) => void;

export const ToastContext = createContext<ShowToast>(() => {});
export const useToast = () => useContext(ToastContext);
