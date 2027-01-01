import { mountAirGaugeApp } from "./ui/app.js";

const appRoot = document.getElementById("app");
if (appRoot) {
  mountAirGaugeApp(appRoot);
}
