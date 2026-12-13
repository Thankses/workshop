import { NextResponse } from "next/server";

export const dynamic = "force-dynamic";

const HOP = new Set([
  "connection",
  "keep-alive",
  "proxy-authenticate",
  "proxy-authorization",
  "te",
  "trailers",
  "transfer-encoding",
  "upgrade",
  "host",
  "content-length",
]);

function upstreamBase(): string {
  const value = process.env.API_UPSTREAM ?? "http://127.0.0.1:8000";
  return value.replace(/\/$/, "");
}

async function proxy(request: Request, path: string[]): Promise<Response> {
  const incoming = new URL(request.url);
  const target = `${upstreamBase()}/api/v1/${path.join("/")}${incoming.search}`;
  const headers = new Headers();
  request.headers.forEach((value, key) => {
    if (!HOP.has(key.toLowerCase())) {
      headers.set(key, value);
    }
  });
  let upstream: Response;
  try {
    upstream = await fetch(target, {
      method: request.method,
      headers,
      body: request.method === "GET" || request.method === "HEAD" ? undefined : await request.arrayBuffer(),
      redirect: "manual",
    });
  } catch {
    return NextResponse.json(
      {
        error: {
          code: "upstream_unavailable",
          message: "API is not reachable",
          fields: {},
          request_id: request.headers.get("x-request-id") ?? "",
        },
      },
      { status: 503 },
    );
  }
  const responseHeaders = new Headers();
  upstream.headers.forEach((value, key) => {
    if (key.toLowerCase() !== "set-cookie" && !HOP.has(key.toLowerCase())) {
      responseHeaders.set(key, value);
    }
  });
  const setCookies = upstream.headers.getSetCookie?.() ?? [];
  for (const cookie of setCookies) {
    responseHeaders.append("set-cookie", cookie);
  }
  const empty = upstream.status === 204 || upstream.status === 205 || upstream.status === 304;
  return new NextResponse(empty ? null : await upstream.arrayBuffer(), {
    status: upstream.status,
    headers: responseHeaders,
  });
}

type Context = { params: Promise<{ path: string[] }> };

export function GET(request: Request, context: Context) {
  return context.params.then((params) => proxy(request, params.path));
}

export function POST(request: Request, context: Context) {
  return context.params.then((params) => proxy(request, params.path));
}

export function PATCH(request: Request, context: Context) {
  return context.params.then((params) => proxy(request, params.path));
}

export function PUT(request: Request, context: Context) {
  return context.params.then((params) => proxy(request, params.path));
}

export function DELETE(request: Request, context: Context) {
  return context.params.then((params) => proxy(request, params.path));
}
