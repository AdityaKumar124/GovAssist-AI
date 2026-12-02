import { Router } from "express";
import { readFileSync, existsSync } from "fs";
import { fileURLToPath } from "url";
import path from "path";
import axios from "axios";

const router = Router();

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const unifiedRegistryPath = path.resolve(__dirname, "data/processed/unified_policy_registry.json");
const AI_SERVICE_URL = process.env.AI_SERVICE_URL || "http://127.0.0.1:8000";

interface UserProfile {
  name?: string;
  age?: number;
  income?: number;
  occupation?: string;
  state?: string;
  gender?: string;
  is_tax_payee?: boolean;
}

function loadRegistrySchemes(): any[] {
  try {
    if (existsSync(unifiedRegistryPath)) {
      const data = readFileSync(unifiedRegistryPath, "utf-8");
      const parsed = JSON.parse(data);
      return parsed.schemes || [];
    }
  } catch (err) {
    console.error("Error reading registry:", err);
  }
  return [];
}

// In-process fallback search if Python AI service is not running
function localFallbackSearch(query: string, schemes: any[], userProfile?: UserProfile) {
  const qLower = query.toLowerCase();
  const qTokens = qLower.split(/\s+/).filter((t) => t.length > 2);

  const matched = schemes.filter((s) => {
    // State check
    if (userProfile?.state && s.level === "State") {
      const schemeState = (s.state || "").toLowerCase();
      if (schemeState !== "all india" && schemeState !== userProfile.state.toLowerCase()) {
        return false;
      }
    }

    const nameMatch = s.name.toLowerCase().includes(qLower) || (s.name_hi && s.name_hi.includes(qLower));
    const descMatch = s.description.toLowerCase().includes(qLower);
    const kwMatch = s.keywords?.some((k: string) => qTokens.some((t) => k.toLowerCase().includes(t)));
    const catMatch = qTokens.some((t) => s.category.toLowerCase().includes(t));

    return nameMatch || descMatch || kwMatch || catMatch;
  });

  return matched.slice(0, 5);
}

// POST /api/chat
router.post("/", async (req, res) => {
  const body = req.body as { message?: unknown; userProfile?: unknown; language?: string };

  if (!body.message || typeof body.message !== "string" || body.message.trim().length === 0) {
    res.status(400).json({ error: "Invalid request: message is required" });
    return;
  }

  const message = body.message.trim();
  const language = body.language || "en";

  let userProfile: UserProfile | undefined;
  if (body.userProfile && typeof body.userProfile === "object") {
    const raw = body.userProfile as Record<string, unknown>;
    userProfile = {
      name: typeof raw.name === "string" ? raw.name : undefined,
      age: typeof raw.age === "number" ? raw.age : undefined,
      income: typeof raw.income === "number" ? raw.income : undefined,
      occupation: typeof raw.occupation === "string" ? raw.occupation : undefined,
      state: typeof raw.state === "string" ? raw.state : undefined,
      gender: typeof raw.gender === "string" ? raw.gender : undefined,
      is_tax_payee: typeof raw.is_tax_payee === "boolean" ? raw.is_tax_payee : undefined,
    };
  }

  // 1. Try Python AI & RAG service
  try {
    const aiResponse = await axios.post(
      `${AI_SERVICE_URL}/query`,
      {
        query: message,
        profile: userProfile,
        language: language,
      },
      { timeout: 3000 }
    );

    if (aiResponse.status === 200 && aiResponse.data) {
      res.json({
        reply: aiResponse.data.reply,
        matchedSchemes: aiResponse.data.matched_schemes,
        citations: aiResponse.data.citations,
        language: aiResponse.data.language,
        dataSource: "python-rag-engine",
      });
      return;
    }
  } catch (err) {
    // Fall back to in-process unified registry retrieval
    console.warn("Python AI service unavailable, using local unified registry fallback.");
  }

  // 2. Local fallback
  const schemes = loadRegistrySchemes();
  const matched = localFallbackSearch(message, schemes, userProfile);

  let reply = "";
  if (matched.length === 0) {
    reply =
      "Namaste! I couldn't find specific schemes matching your query. Please tell me your age, income, occupation, and state so I can suggest the right welfare schemes.";
  } else {
    reply = `Based on your query, here are ${matched.length} government schemes verified from official sources:\n\n`;
    matched.forEach((s, idx) => {
      reply += `${idx + 1}. **${s.name}**\n${s.description}\n\n`;
    });
  }

  // Citations
  const citations = matched.map((s) => ({
    scheme_id: s.id,
    scheme_name: s.name,
    official_url: s.applicationUrl || s.statutory_source,
    ministry: s.implementing_ministry || s.implementing_department || "Government of India",
    is_verified_gov_source: true,
  }));

  res.json({
    reply,
    matchedSchemes: matched,
    citations,
    language,
    dataSource: "local-unified-registry",
  });
});

// POST /api/chat/evaluate
router.post("/evaluate", async (req, res) => {
  const profile = req.body.profile || {};

  try {
    const aiResponse = await axios.post(
      `${AI_SERVICE_URL}/evaluate`,
      { profile },
      { timeout: 4000 }
    );
    if (aiResponse.status === 200 && aiResponse.data) {
      res.json(aiResponse.data);
      return;
    }
  } catch (err) {
    // If AI service unreachable, perform quick local evaluation
    const schemes = loadRegistrySchemes();
    const likelyEligible = schemes.filter((s) => {
      const maxInc = s.eligibility?.maxIncome || s.eligibility?.income_ceiling;
      if (profile.income && maxInc && profile.income > maxInc) return false;
      if (profile.state && s.level === "State") {
        const st = (s.state || "").toLowerCase();
        if (st !== "all india" && st !== profile.state.toLowerCase()) return false;
      }
      return true;
    });

    res.json({
      summary: {
        likely_eligible_count: likelyEligible.length,
        total_evaluated: schemes.length,
      },
      evaluations: {
        LIKELY_ELIGIBLE: likelyEligible.map((s) => ({ scheme: s })),
      },
    });
  }
});

export default router;
