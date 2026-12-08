const fs = require("fs");
const path = require("path");
const { pathToFileURL } = require("url");

const root = path.resolve(__dirname, "..");
const modelPath = path.join(root, "scripts", "models", "qwen2.5-1.5b-instruct-q4_k_m.gguf");
const runtimeDir = path.join(root, "scripts", "node_modules", "node-llama-cpp");
const facts = {
  project: "Астана, Достық 13 мекенжайындағы бір мейрамхананың басқару жүйесі",
  stack: "HTML, CSS, JavaScript, localStorage, Node статикалық сервер",
  goldExamples: 32,
  modelSentimentAccuracy: 0.5938,
  baselineSentimentAccuracy: 0.7813,
  replyPolicy: "ұсынылған жауап автоматты жіберілмейді, менеджер тексереді",
  forecastP50: 9,
  forecastP85: 9,
  forecastP95: 10
};
const factNumbers = new Set(["32", "0.5938", "0.7813", "9", "10", "13"]);

function numbersIn(text) {
  return text.match(/\d+(?:[.,]\d+)?/g) || [];
}

async function main() {
  const started = Date.now();
  const brief = [
    `Жоба: ${facts.project}.`,
    `Стек: ${facts.stack}.`,
    `AI бағалауы: ${facts.goldExamples} эталон, модель sentiment дәлдігі ${facts.modelSentimentAccuracy}, кілтсөз базасы ${facts.baselineSentimentAccuracy}.`,
    `Саясат: ${facts.replyPolicy}.`,
    `Қалған 80 story үшін болжам: P50 ${facts.forecastP50} спринт, P85 ${facts.forecastP85}, P95 ${facts.forecastP95}. Бұл жоспарлы қатар, нақты спринт журналы емес.`
  ].join(" ");
  let generated = "";
  let modelError = "";
  if (!fs.existsSync(modelPath)) {
    modelError = "Модель файлы табылмады. Жауап ойдан толтырылмады.";
  } else {
    const llamaCpp = await import(pathToFileURL(path.join(runtimeDir, "dist", "index.js")).href);
    const llama = await llamaCpp.getLlama({ gpu: false });
    const model = await llama.loadModel({ modelPath });
    const context = await model.createContext({ contextSize: 2048 });
    const sequence = context.getSequence();
    const session = new llamaCpp.LlamaChatSession({
      contextSequence: sequence,
      systemPrompt: "Тек берілген фактілерден 6 қысқа қазақша жол жаз. Жаңа сан қоспа. Құпия дерек сұрама."
    });
    try {
      generated = await session.prompt(brief, { temperature: 0, maxTokens: 220 });
    } catch (error) {
      modelError = error.message;
    } finally {
      session.dispose?.();
      sequence.dispose?.();
    }
  }
  const unknown = numbersIn(generated).filter((n) => !factNumbers.has(n.replace(",", ".")) && n !== "6" && n !== "80");
  const seconds = Math.round((Date.now() - started) / 1000);
  const report = [
    "# 13-апта. PM көмекшісінің апталық есебі",
    "",
    "Кіріс — осы репозиторийдің фактілері. Құпия сөз, телефон, карта нөмірі промптқа кірмеді.",
    "",
    "## Фактілер",
    "",
    brief,
    "",
    "## Модель жазған мәтін",
    "",
    modelError ? `Модель жауап бермеді: ${modelError}` : generated,
    "",
    `Жұмыс уақыты: ${seconds} секунд. Модель: Qwen2.5 1.5B, CPU, temperature 0.`
  ].join("\n");
  const log = [
    "# 13-апта. Тексеру журналы",
    "",
    `Тексеру уақыты: ${seconds} секундтың ішінде сандар қолмен салыстырылды.`,
    "",
    unknown.length
      ? `Модель фактілер тізімінде жоқ сандарды жазды: ${unknown.join(", ")}. Бұл жолдар есепке алынбайды.`
      : "Фактілерден тыс сан табылмады немесе модель жауап бермеді.",
    "",
    "Қате үлесі: жаңа сандар саны / модель мәтініндегі сандар саны.",
    `Модельдегі сандар: ${(numbersIn(generated).length || 0)}. Тізімнен тыс: ${unknown.length}.`,
    numbersIn(generated).length
      ? `Үлес: ${(unknown.length / numbersIn(generated).length).toFixed(4)}.`
      : "Үлес есептелмеді, өйткені модель мәтінінде сан жоқ.",
    "",
    "Таза үнем осы іске қосуда өлшенген тексеру уақытымен шектеледі: " + seconds + " секунд. Қолмен жазылған балама осы сеанста бөлек хронометрмен өлшенбеді, сондықтан үнемделген минут саны жарияланбайды. Модель мәтіні тексерусіз жіберілмейді."
  ].join("\n");
  fs.writeFileSync(path.join(root, "docs", "lab13_generated_report.md"), report, "utf8");
  fs.writeFileSync(path.join(root, "docs", "lab13_error_log.md"), log, "utf8");
  console.log(JSON.stringify({ seconds, modelError, unknown, generated }, null, 2));
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
