/** Client-side RBAC helpers (server remains authoritative). */

const RANK: Record<string, number> = {
  viewer: 1,
  engineer: 2,
  admin: 3,
};

export function roleAtLeast(role: string, minimum: string): boolean {
  return (RANK[role] ?? 0) >= (RANK[minimum] ?? Number.POSITIVE_INFINITY);
}
