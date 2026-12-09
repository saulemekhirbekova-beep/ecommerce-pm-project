const fs = require("fs");
const path = require("path");
const { pathToFileURL } = require("url");

const root = path.resolve(__dirname, "..");
const modelPath = path.join(root, "scripts", "models", "qwen2.5-1.5b-instruct-q4_k_m.gguf");
const runtimeDir = path.join(root, "scripts", "node_modules", "node-llama-cpp");

async function readStdin() {
  const chunks = [];
  for await (const chunk of process.stdin) chunks.push(chunk);
  return Buffer.concat(chunks).toString("utf8");
}

async function main() {
  const prompt = await readStdin();
  if (!fs.existsSync(modelPath)) {
    throw new Error("Жергілікті GGUF файлы табылмады");
  }
  const started = Date.now();
  const llamaCpp = await import(pathToFileURL(path.join(runtimeDir, "dist", "index.js")).href);
  const llama = await llamaCpp.getLlama({ gpu: false });
  const model = await llama.loadModel({ modelPath });
  const context = await model.createContext({ contextSize: 4096 });
  const sequence = context.getSequence();
  const session = new llamaCpp.LlamaChatSession({ contextSequence: sequence });
  try {
    const text = await session.prompt(prompt, { temperature: 0.2, maxTokens: 360 });
    process.stdout.write(JSON.stringify({
      text: String(text || "").trim(),
      model: path.basename(modelPath),
      ms: Date.now() - started
    }));
  } finally {
    session.dispose?.();
    sequence.dispose?.();
  }
}

main().catch((error) => {
  console.error(error.message || error);
  process.exit(1);
});
