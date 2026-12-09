import { describe, expect, it } from "vitest";
import { addedWords, type DiffToken } from "./diff";

const render = (tokens: DiffToken[]) => tokens.map((t) => (t.space ? " " : "") + t.word).join("");
const added = (before: string, after: string) => addedWords(before, after).filter((w) => w.added).map((w) => w.word);

describe("addedWords", () => {
    it("marks only the words a suggestion adds", () => {
        expect(added("Built REST APIs in Python", "Built and tested REST APIs in Python")).toEqual(["and", "tested"]);
    });

    it("ignores case and trailing punctuation when matching", () => {
        expect(added("built rest apis.", "Built REST APIs")).toEqual([]);
    });

    it("keeps every word of the new text in order", () => {
        const after = "Migrated nightly jobs to Celery workers";
        expect(addedWords("Moved nightly jobs to Celery", after).map((w) => w.word).join(" ")).toBe(after);
    });

    it("treats a replaced word as added", () => {
        expect(added("Helped with the deployment", "Led the deployment")).toEqual(["Led"]);
    });

    it("does not mark numbers as new when only the spacing before a unit changed", () => {
        expect(added("Cut p95 latency from 820ms to 240ms", "Reduced p95 latency from 820 ms to 240 ms")).toEqual(["Reduced"]);
    });

    it("still marks a number the original does not have", () => {
        expect(added("Cut API latency", "Cut API latency by 40%")).toEqual(["by", "40", "%"]);
    });

    it("renders the new text exactly as written", () => {
        const after = "Cut p95 latency from 820ms to 240ms, handling ~3M requests daily.";
        expect(render(addedWords("Cut latency", after))).toBe(after);
    });
});
