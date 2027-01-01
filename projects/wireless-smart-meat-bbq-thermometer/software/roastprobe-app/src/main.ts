import './styles.css';
import { RoastProbeDashboard } from './components/DashboardApp';

const root = document.getElementById('app');
if (root) {
  new RoastProbeDashboard(root);
}
