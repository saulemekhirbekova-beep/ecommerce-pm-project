const fs = require("fs");
const path = require("path");
const { pathToFileURL } = require("url");

const ROOT = path.resolve(__dirname, "..");
const APP = path.join(ROOT, "кофейня");
const { SENTIMENTS, CATEGORIES, PRIORITIES } = require(path.join(APP, "ai", "prompt"));

function readJson(file) {
  return JSON.parse(fs.readFileSync(file, "utf8"));
}

function loadRows() {
  return fs.readFileSync(path.join(ROOT, "evals", "dataset.jsonl"), "utf8")
    .split(/\r?\n/)
    .filter(Boolean)
    .map((line) => JSON.parse(line));
}

function extractJson(raw) {
  const text = String(raw || "").trim();
  const start = text.indexOf("{");
  const end = text.lastIndexOf("}");
  if (start === -1 || end <= start) return null;
  try {
    return JSON.parse(text.slice(start, end + 1));
  } catch {
    return null;
  }
}

function validate(value) {
  if (!value || typeof value !== "object") return null;
  if (!SENTIMENTS.includes(value.sentiment)) return null;
  const category = Array.isArray(value.category) ? value.category : [value.category];
  const clean = [...new Set(category.filter((item) => CATEGORIES.includes(item)))];
  if (!clean.length || !PRIORITIES.includes(value.priority)) return null;
  const confidence = Number(value.confidence);
  if (!Number.isFinite(confidence)) return null;
  return {
    sentiment: value.sentiment,
    category: clean,
    priority: value.priority,
    summary: String(value.summary || "").trim(),
    suggested_reply: String(value.suggested_reply || "").trim(),
    confidence
  };
}

async function main() {
  const config = readJson(path.join(APP, "ai-config.json"));
  const modelPath = path.resolve(APP, config.modelPaths[1]);
  const runtimeDir = path.resolve(ROOT, "scripts", "node_modules", "node-llama-cpp");
  const llamaCpp = await import(pathToFileURL(path.join(runtimeDir, "dist", "index.js")).href);
  const llama = await llamaCpp.getLlama({ gpu: false });
  const model = await llama.loadModel({ modelPath });
  const context = await model.createContext({ contextSize: 4096 });
  const grammar = await llama.createGrammarForJsonSchema({
    type: "object",
    properties: {
      sentiment: { enum: SENTIMENTS },
      category: { type: "array", items: { enum: CATEGORIES } },
      priority: { enum: PRIORITIES },
      summary: { type: "string" },
      suggested_reply: { type: "string" },
      confidence: { type: "number" }
    },
    required: ["sentiment", "category", "priority", "summary", "suggested_reply", "confidence"]
  });
  const rows = loadRows();
  const limit = Number(process.env.LAB12_LIMIT || rows.length);
  const modes = (process.env.LAB12_MODES || "zero_shot,few_shot").split(",");
  const outDir = path.join(ROOT, "evals", "results");
  fs.mkdirSync(outDir, { recursive: true });

  for (const mode of modes) {
    const prompt = fs.readFileSync(path.join(ROOT, "evals", "prompts", `${mode}.txt`), "utf8");
    const outFile = path.join(outDir, `${mode}_raw.jsonl`);
    fs.writeFileSync(outFile, "");
    for (const row of rows.slice(0, limit)) {
      const started = Date.now();
      const sequence = context.getSequence();
      const session = new llamaCpp.LlamaChatSession({ contextSequence: sequence, systemPrompt: prompt });
      let raw = "";
      let error = "";
      try {
        raw = await session.prompt(row.text, {
          grammar,
          temperature: 0,
          seed: 42,
          maxTokens: 320
        });
      } catch (err) {
        error = err.message || String(err);
      } finally {
        session.dispose?.();
        sequence.dispose?.();
      }
      const parsed = validate(extractJson(raw));
      const record = {
        id: row.id,
        text: row.text,
        raw,
        parsed,
        parse_ok: Boolean(parsed),
        error,
        ms: Date.now() - started,
        model: path.basename(modelPath),
        temperature: 0,
        seed: 42,
        mode
      };
      fs.appendFileSync(outFile, JSON.stringify(record) + "\n");
      console.log(`${mode} ${row.id} ${record.ms}ms ${parsed ? parsed.sentiment : "PARSE_FAIL"}`);
    }
  }
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
