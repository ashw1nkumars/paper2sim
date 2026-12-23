/** Tiny hash router: "#/" is the start screen, "#/job/<id>" is a run. */
export function jobIdFromHash(hash: string): string | null {
  const m = hash.match(/^#\/job\/([\w-]+)/);
  return m ? m[1] : null;
}

export function jobHref(id: string): string {
  return `#/job/${id}`;
}

export function cssVar(name: string): string {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}
