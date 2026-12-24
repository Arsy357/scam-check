/** Normally public/sw.js answers this on the phone. If it isn't running yet, just open the app. */
export function POST(request: Request) {
  return Response.redirect(new URL("/", request.url), 303);
}
