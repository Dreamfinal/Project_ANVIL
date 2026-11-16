/** The pipes of a flow laid beside the page (route.ts `lay`, phase 7 item 88): a layout in, every route out. */
import { layRoutes, type Layout } from "./routeCore";

self.onmessage = (e: MessageEvent<Layout>) => { postMessage([...layRoutes(e.data)]); };
