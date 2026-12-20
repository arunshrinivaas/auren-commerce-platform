import { cookies } from "next/headers";
import { NextRequest, NextResponse } from "next/server";

import { getServerBackendUrl } from "@/lib/config";

const TOKEN_COOKIE = "auren_token";
const CART_COOKIE = "auren_cart_session";
const WISHLIST_COOKIE = "auren_wishlist_session";
const DISCOVERY_COOKIE = "auren_discovery_session";
const CONCIERGE_COOKIE = "auren_concierge_session";

async function proxyRequest(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> }
): Promise<NextResponse> {
  const { path } = await context.params;
  const joinedPath = path.join("/");
  const backendBase = getServerBackendUrl();
  const targetUrl = `${backendBase}/api/v1/${joinedPath}${request.nextUrl.search}`;

  const cookieStore = await cookies();
  const token = cookieStore.get(TOKEN_COOKIE)?.value;
  const cartSession = cookieStore.get(CART_COOKIE)?.value;
  const wishlistSession = cookieStore.get(WISHLIST_COOKIE)?.value;
  const discoverySession = cookieStore.get(DISCOVERY_COOKIE)?.value;
  const conciergeSession = cookieStore.get(CONCIERGE_COOKIE)?.value;

  const headers = new Headers();
  const contentType = request.headers.get("content-type");
  if (contentType) {
    headers.set("content-type", contentType);
  }
  if (token) {
    headers.set("authorization", `Bearer ${token}`);
  }
  if (cartSession) {
    headers.set("x-cart-session", cartSession);
  }
  if (wishlistSession) {
    headers.set("x-wishlist-session", wishlistSession);
  }
  if (discoverySession) {
    headers.set("x-discovery-session", discoverySession);
  }
  if (conciergeSession) {
    headers.set("x-concierge-session", conciergeSession);
  }

  const hasBody = !["GET", "HEAD"].includes(request.method.toUpperCase());
  const body = hasBody ? await request.arrayBuffer() : undefined;

  let backendResponse: Response;
  try {
    backendResponse = await fetch(targetUrl, {
      method: request.method,
      headers,
      body,
      cache: "no-store",
      signal: AbortSignal.timeout(
        joinedPath.includes("reconstruct-from-video") ? 90000 : 15000
      ),
    });
  } catch (err) {
    const isTimeout =
      err instanceof Error &&
      (err.name === "TimeoutError" || err.name === "AbortError");
    return NextResponse.json(
      {
        detail: isTimeout
          ? "The AUREN commerce service timed out."
          : "Unable to reach the AUREN commerce service.",
      },
      { status: isTimeout ? 504 : 502 }
    );
  }

  const respContentType = backendResponse.headers.get("content-type") || "";
  if (
    respContentType.startsWith("image/") ||
    respContentType.startsWith("model/") ||
    respContentType.includes("octet-stream")
  ) {
    const binBuf = await backendResponse.arrayBuffer();
    return new NextResponse(binBuf, {
      status: backendResponse.status,
      headers: {
        "content-type": respContentType,
        "cache-control": backendResponse.headers.get("cache-control") || "private, no-store",
      },
    });
  }

  const responseText = await backendResponse.text();
  const isAuthEndpoint =
    joinedPath === "auth/login" || joinedPath === "auth/register";

  let parsedJson: Record<string, unknown> | null = null;
  if (responseText) {
    try {
      parsedJson = JSON.parse(responseText) as Record<string, unknown>;
    } catch {
      parsedJson = null;
    }
  }

  let outgoingBody = responseText;
  let jwtToSet: { value: string; maxAge: number } | null = null;

  if (isAuthEndpoint && backendResponse.ok && parsedJson) {
    const tokenObj = parsedJson.token as
      | { access_token?: string; expires_in?: number }
      | undefined;
    if (tokenObj?.access_token) {
      jwtToSet = {
        value: tokenObj.access_token,
        maxAge: Number(tokenObj.expires_in) || 3600,
      };
      // Strip raw JWT from client JSON so sensitive token stays strictly in HttpOnly cookie.
      const sanitized = {
        ...parsedJson,
        token: {
          token_type: "bearer",
          expires_in: jwtToSet.maxAge,
        },
      };
      outgoingBody = JSON.stringify(sanitized);
    }
  }

  const res = new NextResponse(
    backendResponse.status === 204 || backendResponse.status === 304
      ? null
      : outgoingBody,
    {
      status: backendResponse.status,
    headers: {
      "content-type":
        backendResponse.headers.get("content-type") || "application/json",
    },
  });

  const isHttps =
    request.nextUrl.protocol === "https:" ||
    request.headers.get("x-forwarded-proto")?.split(",")[0]?.trim() === "https";

  const returnedCartSession = backendResponse.headers.get("x-cart-session");
  if (returnedCartSession) {
    res.cookies.set(CART_COOKIE, returnedCartSession, {
      httpOnly: true,
      sameSite: "lax",
      path: "/",
      secure: isHttps,
      maxAge: 60 * 60 * 24 * 30,
    });
  }

  const returnedWishlistSession = backendResponse.headers.get("x-wishlist-session");
  if (returnedWishlistSession) {
    res.cookies.set(WISHLIST_COOKIE, returnedWishlistSession, {
      httpOnly: true,
      sameSite: "lax",
      path: "/",
      secure: isHttps,
      maxAge: 60 * 60 * 24 * 30,
    });
  }

  const returnedDiscoverySession = backendResponse.headers.get("x-discovery-session");
  if (returnedDiscoverySession) {
    res.cookies.set(DISCOVERY_COOKIE, returnedDiscoverySession, {
      httpOnly: true,
      sameSite: "lax",
      path: "/",
      secure: isHttps,
      maxAge: 60 * 60 * 24 * 30,
    });
  }

  const returnedConciergeSession = backendResponse.headers.get("x-concierge-session");
  if (returnedConciergeSession) {
    res.cookies.set(CONCIERGE_COOKIE, returnedConciergeSession, {
      httpOnly: true,
      sameSite: "lax",
      path: "/",
      secure: isHttps,
      maxAge: 60 * 60 * 24 * 7,
    });
  }

  if (jwtToSet) {
    res.cookies.set(TOKEN_COOKIE, jwtToSet.value, {
      httpOnly: true,
      sameSite: "lax",
      path: "/",
      secure: isHttps,
      maxAge: jwtToSet.maxAge,
    });
  }

  return res;
}

export async function GET(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> }
) {
  return proxyRequest(request, context);
}

export async function POST(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> }
) {
  return proxyRequest(request, context);
}

export async function PUT(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> }
) {
  return proxyRequest(request, context);
}

export async function PATCH(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> }
) {
  return proxyRequest(request, context);
}

export async function DELETE(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> }
) {
  return proxyRequest(request, context);
}
