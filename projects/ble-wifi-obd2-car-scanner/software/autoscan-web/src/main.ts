import './style.css';
import { AutoScanApp } from './ui/app.ts';

const root = document.getElementById('app');
if (root) {
  const app = new AutoScanApp(root);
  void app.start();
}
