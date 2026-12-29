// Next.js App Router route handler — demonstrates path-based route detection.
export async function GET() {
  return Response.json({ status: "ok" });
}

export async function POST(request: Request) {
  const body = await request.json();
  return Response.json(body);
}
