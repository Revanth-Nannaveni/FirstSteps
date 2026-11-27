import { createContext, useContext } from "react";

import type { User } from "./api";

interface UserContextValue {
  user: User;
  signOut: () => void;
}

export const UserContext = createContext<UserContextValue | null>(null);

/** The signed-in user. Only used inside the signed-in app, so it is always set. */
export function useUser(): UserContextValue {
  const value = useContext(UserContext);
  if (!value) throw new Error("useUser outside UserContext");
  return value;
}

export const ROLE_LABEL: Record<User["role"], string> = { maker: "Maker", checker: "Checker", admin: "Admin" };
