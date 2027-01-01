import './styles.css';
import { BiasSyncApp } from './ui/App.ts';

const root = document.getElementById('app');
if (!root) throw new Error('#app root container missing');

const app = new BiasSyncApp(root);
app.mount();
