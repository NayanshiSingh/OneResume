import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, authApi, draftsApi } from "./api";

function respond(status: number, body?: unknown) {
    const fetchMock = vi.fn().mockResolvedValue(
        new Response(body === undefined ? null : JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } }),
    );
    vi.stubGlobal("fetch", fetchMock);
    return fetchMock;
}

afterEach(() => vi.unstubAllGlobals());

describe("api client", () => {
    it("sends JSON to the same origin with the session cookie", async () => {
        const fetchMock = respond(200, { id: "u1", email: "a@example.com", created_at: "2026-01-01" });
        await authApi.login({ email: "a@example.com", password: "secret-password" });
        const [path, init] = fetchMock.mock.calls[0];
        expect(path).toBe("/api/auth/login");
        expect(init.method).toBe("POST");
        expect(init.credentials).toBe("same-origin");
        expect(JSON.parse(init.body)).toEqual({ email: "a@example.com", password: "secret-password" });
    });

    it("turns a FastAPI error detail into the error message", async () => {
        respond(409, { detail: "This draft changed since you loaded it. Reload and try again." });
        const error = await draftsApi.get("d1").catch((e: unknown) => e);
        expect(error).toBeInstanceOf(ApiError);
        expect(error).toMatchObject({ status: 409, message: "This draft changed since you loaded it. Reload and try again." });
    });

    it("joins validation errors", async () => {
        respond(422, { detail: [{ msg: "Field required" }, { msg: "Too short" }] });
        await expect(authApi.me()).rejects.toThrow("Field required; Too short");
    });

    it("falls back to the status when the body has no detail", async () => {
        vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response("oops", { status: 502 })));
        await expect(authApi.me()).rejects.toThrow("Request failed (502)");
    });

    it("returns nothing for 204 responses", async () => {
        respond(204);
        await expect(draftsApi.delete("d1")).resolves.toBeUndefined();
    });
});
