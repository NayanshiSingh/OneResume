export interface DiffToken {
    word: string;
    added: boolean;
    /** Whether whitespace came before this token in the new text, so it renders exactly as written. */
    space: boolean;
}

// Numbers and words are separate tokens, so "820ms" and "820 ms" compare as the same "820" and "ms".
const TOKEN = /(\s*)(\d+(?:[.,]\d+)*|[^\s\d]+)/g;

function tokenize(text: string): { word: string; space: boolean }[] {
    return [...text.matchAll(TOKEN)].map((m, i) => ({ word: m[2], space: i > 0 && m[1].length > 0 }));
}

/** Token-level diff: marks which parts of `after` are not in `before` (longest common subsequence). */
export function addedWords(before: string, after: string): DiffToken[] {
    const a = tokenize(before);
    const b = tokenize(after);
    const norm = (w: string) => w.toLowerCase().replace(/[.,;:!?]+$/, "");
    const same = (i: number, j: number) => norm(a[i].word) === norm(b[j].word);
    const lcs = Array.from({ length: a.length + 1 }, () => new Array<number>(b.length + 1).fill(0));
    for (let i = a.length - 1; i >= 0; i--) {
        for (let j = b.length - 1; j >= 0; j--) {
            lcs[i][j] = same(i, j) ? lcs[i + 1][j + 1] + 1 : Math.max(lcs[i + 1][j], lcs[i][j + 1]);
        }
    }
    const result: DiffToken[] = [];
    let i = 0;
    for (let j = 0; j < b.length; j++) {
        if (i < a.length && same(i, j)) {
            result.push({ ...b[j], added: false });
            i++;
        } else if (i < a.length && lcs[i + 1][j] >= lcs[i][j + 1]) {
            i++;
            j--;
        } else {
            result.push({ ...b[j], added: true });
        }
    }
    return result;
}
