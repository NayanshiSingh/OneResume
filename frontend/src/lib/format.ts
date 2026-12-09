/** "Backend Engineer · Acme", or just the role when no company was given. */
export function roleLabel({ job_title, company }: { job_title: string; company?: string }): string {
    return company ? `${job_title} · ${company}` : job_title;
}
