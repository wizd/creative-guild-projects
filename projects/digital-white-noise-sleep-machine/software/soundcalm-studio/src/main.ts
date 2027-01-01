import './styles.css';
import { mountSoundCalmStudio } from './ui/studioApp';

const appEl = document.querySelector<HTMLElement>('#app');
if (appEl) {
  mountSoundCalmStudio(appEl);
}
