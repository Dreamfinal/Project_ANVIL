import { useState, type ComponentProps } from "react";
import { later } from "../later";

/** ชั่วคราว (phase 7 item 204): the box opens the new tuning screen (TuneScreen) or the old panel screen, while
 *  คุณTop tries the new one. The choice is kept on this computer. When the new screen is approved this file and
 *  PanelScreen.tsx go, and Inspector opens TuneScreen itself. */
const PanelScreen = later(() => import("./PanelScreen"));
const TuneScreen = later(() => import("./TuneScreen"));
const KEY = "anvil.panel.screen";

type Props = Omit<ComponentProps<typeof import("./TuneScreen").default>, "onOldScreen">;

export default function PanelSwitch(props: Props) {
  const [screen, setScreen] = useState<"new" | "old">(() => {
    try { return localStorage.getItem(KEY) === "new" ? "new" : "old"; } catch { return "old"; }
  });
  const pick = (s: "new" | "old") => { setScreen(s); try { localStorage.setItem(KEY, s); } catch { /* ignore */ } };
  return screen === "new"
    ? <TuneScreen {...props} onOldScreen={() => pick("old")} />
    : <PanelScreen {...props} onTryNew={() => pick("new")} />;
}
