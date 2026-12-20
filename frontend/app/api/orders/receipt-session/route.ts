import { NextRequest, NextResponse } from "next/server";

const RECEIPT_COOKIE = "auren_order_receipt";

export async function POST(request: NextRequest): Promise<NextResponse> {
  const body = (await request.json().catch(() => ({}))) as {
    order_number?: string;
    receipt_token?: string;
  };
  const orderNumber = (body.order_number ?? "").trim().toUpperCase();
  const receiptToken = (body.receipt_token ?? "").trim();
  if (!orderNumber || !receiptToken) {
    return NextResponse.json({ detail: "Invalid receipt payload." }, { status: 400 });
  }

  const res = NextResponse.json({ ok: true });
  res.cookies.set(RECEIPT_COOKIE, `${orderNumber}:${receiptToken}`, {
    httpOnly: true,
    sameSite: "lax",
    path: "/orders",
    maxAge: 60 * 60 * 24,
  });
  return res;
}
