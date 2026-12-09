import type { CoverageItem } from "@/lib/api";
import styles from "./CoverageDetail.module.css";

export function formatMonths(months: number): string {
    const years = Math.floor(months / 12);
    const rest = months % 12;
    if (years === 0) return `${rest} mo`;
    return rest ? `${years} yr ${rest} mo` : `${years} yr`;
}

/** Only the skills list mentions it: no experience, project, or other entry shows it. */
export function isListedOnly(item: CoverageItem): boolean {
    return !item.years && item.label === "needs_confirmation" && item.evidence.every((e) => e.kind === "skill");
}

function YearsDetail({ item }: { item: CoverageItem }) {
    const years = item.years!;
    const source = years.matched_on.length ? `jobs that mention ${years.matched_on.join(", ")}` : "all your jobs";
    return (
        <div className={styles.detail}>
            <span>
                {years.required > 0 ? `Asks for at least ${years.required} year(s).` : "Asks for no minimum."}{" "}
                Counted <strong>{formatMonths(years.total_months)}</strong> from {source}; overlapping months count once.
            </span>
            {years.counted.length > 0 && (
                <ul className={styles.list}>
                    {years.counted.map((c) => <li key={c.id}>{c.title} · {formatMonths(c.months ?? 0)}</li>)}
                </ul>
            )}
            {years.unreadable.length > 0 && (
                <span>Not counted because the dates can&apos;t be read: {years.unreadable.map((u) => u.title).join(", ")}.</span>
            )}
            {item.label === "needs_confirmation" && <span>Check these are the kind of experience the job means.</span>}
        </div>
    );
}

/** Why a requirement got its label, in words the applicant can check. */
export function CoverageDetail({ item }: { item: CoverageItem }) {
    if (item.years) return <YearsDetail item={item} />;
    if (item.label === "not_found") {
        if (item.related.length === 0) return <span className={styles.detail}>No evidence in your profile.</span>;
        return (
            <div className={styles.detail}>
                <span>Considered, but none of these mention &ldquo;{item.requirement}&rdquo;, so they don&apos;t count:</span>
                <ul className={styles.list}>{item.related.map((e) => <li key={e.id}>{e.text}</li>)}</ul>
            </div>
        );
    }
    if (isListedOnly(item)) return <span className={styles.detail}>Only in your skills list.</span>;
    if (item.label === "needs_confirmation") {
        return <span className={styles.detail}>Only described as helping: &ldquo;{item.evidence[0]?.text}&rdquo;</span>;
    }
    return <span className={styles.detail}>{item.evidence[0]?.text}</span>;
}
