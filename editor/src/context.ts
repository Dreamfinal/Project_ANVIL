import { createContext } from "react";

export type EditorApi = {
  toggleCollapse: (groupId: string) => void;
  countInside: (groupId: string) => number;
};

export const EditorContext = createContext<EditorApi>({
  toggleCollapse: () => {},
  countInside: () => 0,
});
