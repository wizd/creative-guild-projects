import './styles.css';
import { mountSolarAlertApp } from './ui/renderApp';

const root = document.querySelector<HTMLElement>('#app');
if (root) {
  mountSolarAlertApp(root);
}
