import "./styles/index.css";

import { applyQueryRoute } from "./app.js";
import { createRouter } from "@/core/router";
import { renderShell, syncShell } from "@/ui/shell";

const homePage = (await import("@/pages/home")).default;
const sourcePage = (await import("@/pages/source")).default;
const cameraPage = (await import("@/pages/camera")).default;
const previewPage = (await import("@/pages/preview")).default;
const loadingPage = (await import("@/pages/loading")).default;
const resultPage = (await import("@/pages/result")).default;
const failPage = (await import("@/pages/fail")).default;
const guidePage = (await import("@/pages/guide")).default;
const historyPage = (await import("@/pages/history")).default;
const profilePage = (await import("@/pages/profile")).default;

const pages = Object.freeze({
  home: homePage,
  source: sourcePage,
  camera: cameraPage,
  preview: previewPage,
  loading: loadingPage,
  result: resultPage,
  fail: failPage,
  guide: guidePage,
  history: historyPage,
  profile: profilePage,
});

const mount = document.querySelector("#app");
const { screenRoot } = renderShell(mount);

const router = createRouter({
  root: screenRoot,
  pages,
  defaultRoute: "home",
  onChange: (id) => syncShell(id),
});

await router.start();
await applyQueryRoute();
