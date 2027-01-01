function $(id) {
  return document.getElementById(id);
}

function wait(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function moveFinger(finger, x, y) {
  finger.style.left = `${x}px`;
  finger.style.top = `${y}px`;
}

function centerOf(el, stage) {
  const a = el.getBoundingClientRect();
  const b = stage.getBoundingClientRect();
  return {
    x: a.left - b.left + a.width / 2 - 27,
    y: a.top - b.top + a.height / 2 - 27,
  };
}
