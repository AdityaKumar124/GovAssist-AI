import { Router } from "express";
import { readFileSync, existsSync } from "fs";
import { fileURLToPath } from "url";
import path from "path";

const router = Router();

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const unifiedRegistryPath = path.resolve(__dirname, "data/processed/unified_policy_registry.json");
const fallbackPath = path.resolve(__dirname, "schemes.json");

interface Scheme {
  id: string;
  name: string;
  name_hi?: string;
  description: string;
  category: string;
  level?: string;
  state?: string;
  eligibility: any;
  statutory_exclusions?: string[];
  benefits: any;
  financial_assistance?: any;
  applicationUrl?: string;
  is_official_source?: boolean;
  statutory_source?: string;
  documents?: string[];
  keywords?: string[];
  policy_versions?: any[];
  discrepancy_flags?: string[];
  verification_meta?: any;
}

function loadRegistrySchemes(): { metadata: any; schemes: Scheme[] } {
  try {
    if (existsSync(unifiedRegistryPath)) {
      const data = readFileSync(unifiedRegistryPath, "utf-8");
      const parsed = JSON.parse(data);
      return {
        metadata: parsed.metadata || {},
        schemes: parsed.schemes || []
      };
    }
  } catch (err) {
    console.error("Error reading unified policy registry:", err);
  }

  // Fallback to legacy schemes.json if unified registry is unavailable
  try {
    if (existsSync(fallbackPath)) {
      const data = readFileSync(fallbackPath, "utf-8");
      return {
        metadata: { version: "legacy" },
        schemes: JSON.parse(data)
      };
    }
  } catch (err) {
    console.error("Error reading fallback schemes:", err);
  }

  return { metadata: {}, schemes: [] };
}

// GET /api/schemes
// Supports filters: ?category=&level=&state=&search=&id=
router.get("/", (req, res) => {
  try {
    const { metadata, schemes } = loadRegistrySchemes();
    const { category, level, state, search, id } = req.query;

    let filtered = schemes;

    if (id && typeof id === "string") {
      const scheme = schemes.find((s) => s.id === id);
      if (!scheme) {
        res.status(404).json({ error: "Scheme not found" });
        return;
      }
      res.json(scheme);
      return;
    }

    if (category && typeof category === "string") {
      filtered = filtered.filter(
        (s) => s.category.toLowerCase() === category.toLowerCase()
      );
    }

    if (level && typeof level === "string") {
      filtered = filtered.filter(
        (s) => (s.level || "Central").toLowerCase() === level.toLowerCase()
      );
    }

    if (state && typeof state === "string" && state.toLowerCase() !== "all india") {
      filtered = filtered.filter(
        (s) => (s.state || "All India").toLowerCase() === "all india" ||
               (s.state || "").toLowerCase() === state.toLowerCase()
      );
    }

    if (search && typeof search === "string" && search.trim().length > 0) {
      const q = search.toLowerCase().trim();
      filtered = filtered.filter((s) => {
        const nameMatch = s.name.toLowerCase().includes(q) || (s.name_hi && s.name_hi.includes(q));
        const descMatch = s.description.toLowerCase().includes(q);
        const kwMatch = s.keywords ? s.keywords.some((k) => k.toLowerCase().includes(q)) : false;
        return nameMatch || descMatch || kwMatch;
      });
    }

    res.json({
      metadata: {
        ...metadata,
        results_count: filtered.length
      },
      schemes: filtered
    });
  } catch (error) {
    res.status(500).json({ error: "Failed to load government schemes" });
  }
});

export default router;
