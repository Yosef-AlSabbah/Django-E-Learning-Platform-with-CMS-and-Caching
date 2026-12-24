// Reorder a list by dragging its handles or with the move buttons.
//
// <ol data-sort-url="..." data-saved="..." data-failed="..."> holds items with
// data-id, a [data-handle], and buttons with data-move="up" or "down".

const token = document.querySelector('meta[name="csrf-token"]').content;

for (const list of document.querySelectorAll('[data-sort-url]')) {
  const status = document.getElementById(list.dataset.status);
  const items = () => [...list.children].filter((item) => item.dataset.id);

  const refresh = () => {
    const all = items();
    all.forEach((item, index) => {
      const number = item.querySelector('[data-number]');
      if (number) number.textContent = index + 1;
      item.querySelector('[data-move="up"]').disabled = index === 0;
      item.querySelector('[data-move="down"]').disabled = index === all.length - 1;
    });
  };

  const save = async () => {
    refresh();
    const order = Object.fromEntries(items().map((item, index) => [item.dataset.id, index]));
    let saved = false;
    try {
      const response = await fetch(list.dataset.sortUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': token },
        body: JSON.stringify(order),
      });
      saved = response.ok;
    } catch {
      saved = false;
    }
    status.textContent = saved ? list.dataset.saved : list.dataset.failed;
    status.classList.toggle('field-error', !saved);
  };

  list.addEventListener('click', (event) => {
    const button = event.target.closest('[data-move]');
    if (!button) return;
    const item = button.closest('[data-id]');
    if (button.dataset.move === 'up') item.previousElementSibling?.before(item);
    else item.nextElementSibling?.after(item);
    save();
    // At either end the pressed button is disabled, so move focus to its twin.
    (button.disabled ? item.querySelector('[data-move]:not(:disabled)') : button)?.focus();
  });

  list.addEventListener('pointerdown', (event) => {
    const handle = event.target.closest('[data-handle]');
    if (!handle || event.button !== 0) return;
    event.preventDefault();
    const item = handle.closest('[data-id]');
    const before = items().indexOf(item);
    let grabbed = event.clientY;
    handle.setPointerCapture(event.pointerId);
    item.classList.add('dragging');

    const move = (moved) => {
      item.style.transform = `translateY(${moved.clientY - grabbed}px)`;
      const swap = (neighbour, place) => {
        const old = item.offsetTop;
        neighbour[place](item);
        // Setting the item down elsewhere releases the pointer in some browsers.
        handle.setPointerCapture(moved.pointerId);
        grabbed += item.offsetTop - old;
        item.style.transform = `translateY(${moved.clientY - grabbed}px)`;
      };
      const next = item.nextElementSibling;
      const previous = item.previousElementSibling;
      const middle = (box) => box.top + box.height / 2;
      const here = item.getBoundingClientRect();
      if (next && here.bottom > middle(next.getBoundingClientRect())) swap(next, 'after');
      else if (previous && here.top < middle(previous.getBoundingClientRect())) swap(previous, 'before');
    };
    const drop = () => {
      handle.removeEventListener('pointermove', move);
      handle.removeEventListener('pointerup', drop);
      handle.removeEventListener('pointercancel', drop);
      item.classList.remove('dragging');
      item.style.transform = '';
      if (items().indexOf(item) !== before) save();
    };
    handle.addEventListener('pointermove', move);
    handle.addEventListener('pointerup', drop);
    handle.addEventListener('pointercancel', drop);
  });

  refresh();
}
