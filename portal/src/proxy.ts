import { NextResponse, type NextRequest } from "next/server";

import { mayOpenAdmin } from "@/lib/admin/gate";

/** Desligada ou sem permissão, a área administrativa não existe. */
export async function proxy(request: NextRequest): Promise<NextResponse> {
  const allowed = await mayOpenAdmin(
    process.env.API_INTERNA || "http://localhost:8000",
    request.headers.get("cookie"),
  );
  if (allowed) {
    return NextResponse.next();
  }
  return new NextResponse("Página não encontrada.", {
    status: 404,
    headers: {
      "Content-Type": "text/plain; charset=utf-8",
      "Cache-Control": "no-store",
    },
  });
}

export const config = { matcher: "/admin/:path*" };
