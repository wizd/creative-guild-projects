import './style.css';
import { PocketMeterApp } from './app';

const root = document.getElementById('app');
if (root) {
  new PocketMeterApp(root);
}
