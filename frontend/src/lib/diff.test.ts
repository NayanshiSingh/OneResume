import { describe, expect, it } from "vitest";
import { addedWords } from "./diff";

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
});
