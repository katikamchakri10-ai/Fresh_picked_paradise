import { readFile } from "node:fs/promises";
import { GoogleGenAI } from "@google/genai";
import type { Config } from "@netlify/functions";

export const config: Config = {
  path: "/chatbot-api",
  rateLimit: {
    windowLimit: 10,
    windowSize: 60,
    aggregateBy: ["ip", "domain"],
  },
};

export default async function chatbot(request: Request): Promise<Response> {
  if (request.method !== "POST") {
    return Response.json({ error: "Use POST to send a question." }, {
      status: 405,
      headers: { Allow: "POST" },
    });
  }

  let form: FormData;
  try {
    form = await request.formData();
  } catch {
    return Response.json({ error: "Invalid form data." }, { status: 400 });
  }

  const message = form.get("message");
  const question = typeof message === "string" ? message.trim() : "";
  if (!question || question.length > 1000) {
    const error = question
      ? "Please keep your question to 1000 characters or fewer."
      : "Please enter a question.";
    return Response.json({ error }, { status: 400 });
  }

  try {
    const guide = await readFile("knowledge/frutika_info.pdf", "base64");
    const ai = new GoogleGenAI({});
    const response = await ai.models.generateContent({
      model: "gemini-flash-lite-latest",
      contents: [{
        role: "user",
        parts: [
          { inlineData: { mimeType: "application/pdf", data: guide } },
          { text: question },
        ],
      }],
      config: {
        systemInstruction: "You are the Frutika storefront support assistant. Answer using only facts in the supplied Frutika guide. If the guide does not answer the question, say you cannot confirm the information.",
        maxOutputTokens: 512,
      },
    });
    const answer = response.text?.trim();
    if (answer) {
      return Response.json({ answer });
    }
  } catch {
    return Response.json({ error: "The assistant is temporarily unavailable. Please try again." }, {
      status: 503,
    });
  }

  return Response.json({ error: "The assistant returned no answer. Please try again." }, {
    status: 503,
  });
}
