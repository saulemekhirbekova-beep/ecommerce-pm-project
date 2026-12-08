const history = [8, 10, 9, 11, 7, 12];
const remaining = 80;
const runs = 10000;
let seed = 20261208;
function rand() {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
}
const samples = [];
for (let i = 0; i < runs; i++) {
  let done = 0;
  let sprints = 0;
  while (done < remaining && sprints < 40) {
    done += history[Math.floor(rand() * history.length)];
    sprints += 1;
  }
  samples.push(sprints);
}
samples.sort((a, b) => a - b);
const at = (p) => samples[Math.min(samples.length - 1, Math.floor(p * samples.length))];
const result = {
  input: "жоспарлы оқу қатары, нақты 6 спринт журналы жоқ",
  history,
  remainingStories: remaining,
  runs,
  p50: at(0.5),
  p85: at(0.85),
  p95: at(0.95),
  min: samples[0],
  max: samples[samples.length - 1]
};
console.log(JSON.stringify(result));
