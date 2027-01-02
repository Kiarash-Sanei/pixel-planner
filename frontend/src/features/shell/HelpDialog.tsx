import ConfirmButton from '@/shared/ui/ConfirmButton';
import Dialog from '@/shared/ui/Dialog';

const REPO_URL = 'https://github.com/Kiarash-Sanei/pixel-planner';

export default function HelpDialog({ onClose, onClearAll }: { onClose: () => void; onClearAll: () => void }) {
  return (
    <Dialog title="Help" onClose={onClose}>
      <section className="dialog-section">
        <h3>About Pixel</h3>
        <p>Select any day in the calendar to set its mood, write its diary and plan it hour by hour. Click or drag on the timeline to add an event, drag an event to move it, or drag its bottom edge to change its length.</p>
        <p>Each event is serious or fun. Mark it as done to count its hours for the day, the year and the Year PNG. Use “Make this a date” to add a person, a description and the events that belong to it.</p>
        <p>Hours of sleep run from the end of the last event the day before to the start of the day’s first event. If that is wrong, correct it on the day’s page. They are in the Year PNG too.</p>
        <p>Tasks have their own board and no fixed day. Give one a due date, or let it wait for other tasks. Drag a task onto a day’s timeline, or choose “Plan it”, to make time for it. In Books, save the page you reached each day.</p>
        <p>Mark habits on the day’s page. Review shows each week in numbers and what goes together with your mood. Press / to search everything. The button above the calendar makes Jalali or Gregorian the main calendar.</p>
        <p>Pixel, the character in the corner, comments on what you do and points out what matters today. It follows fixed rules on your own data, without AI. Select it to see its messages, or hide it in the profile menu.</p>
        <p className="dialog-hint">Everything is saved to your account and only visible after logging in.</p>
      </section>

      <section className="dialog-section">
        <h3>AI agents</h3>
        <p>Claude, ChatGPT and other agents can use your planner for you. Open the profile menu and choose “Connected agents” to add one, see what it changed, or disconnect it.</p>
      </section>

      <section className="dialog-section">
        <h3>Clear moods</h3>
        <p>Removes every mood, tag and note. Your diary, events, dates, tasks, sleep, books and habits stay.</p>
        <div className="dialog-btn-row">
          <ConfirmButton label="Clear all moods" confirmLabel="Tap again to confirm" onConfirm={onClearAll} />
        </div>
      </section>

      <section className="dialog-section">
        <h3>iPhone / iPad</h3>
        <p>In Safari, tap Share → Add to Home Screen → Add.</p>
        <h3>Android</h3>
        <p>In Chrome, open the ⋮ menu and choose Install or Add to Home screen.</p>
      </section>

      <footer>
        <div className="footer-links">
          <a href={REPO_URL} target="_blank" rel="noopener noreferrer">Source code</a>
          <a href="https://github.com/peterkuo/mood-pixels" target="_blank" rel="noopener noreferrer">Inspired by Mood Pixels by TaiOne</a>
          <a href="/LICENSE.txt">© 2026 TaiOne · MIT License</a>
        </div>
      </footer>
    </Dialog>
  );
}
