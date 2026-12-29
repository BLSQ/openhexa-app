import express from "express";
import next from "next";
import proxy from "express-http-proxy";
const port = process.env.PORT ?? 3000;
const dev = process.env.NODE_ENV !== "production";
const api_url = process.env.OPENHEXA_BACKEND_URL ?? "localhost:8000";
const api_base_path = process.env.NEXT_PUBLIC_API_BASE_PATH ?? "";
const max_request_body_size = process.env.MAX_REQUEST_BODY_SIZE ?? "10mb";

const app = next({ dev });
const handle = app.getRequestHandler();

const API_PATHS = [
  "/graphql/",
  "/auth/logout",
  "/auth/login-link/",
  "/static/",
  "/admin/",
  "/analytics/track/",
  "/files/up",
  "/files/dl",
  "/data-studio/",
  "/superset",
  "/mcp/",
  "/oauth/",
  "/.well-known/",
  "/dashboard/", // django-sql-dashboard
];

app.prepare().then(async () => {
  const server = express();

  // Redirect /dashboards/[externalId] to /superset/dashboards/external/[externalId]
  // This is a temporary redirect until we have completely migrated from the older dashboard embedding solution
  server.get("/dashboards/:externalId", (req, res) => {
    res.redirect(301, `/superset/dashboard/external/${req.params.externalId}`);
  });

  server.use(
    "/",
    proxy(api_url, {
      // Decides whether to proxy a request to the backend.
      // When an API base path prefix is configured (e.g. /api),
      // we strip it before sending it.
      filter: function (req) {
        const hasPrefix =
          api_base_path && req.path.startsWith(api_base_path + "/");
        const realPath = hasPrefix
          ? req.path.replace(api_base_path, "") || "/"
          : req.path;

        // Let Next.js handle GET requests to MCP pages while still proxying
        // API sub-routes (e.g. /mcp/tools.json) and POST/DELETE to the backend.
        const MCP_PAGES = [
          "/mcp",
          "/mcp/",
          "/mcp/wiki",
          "/mcp/wiki/",
          "/mcp/authorize",
          "/mcp/authorize/",
        ];
        if (req.method === "GET" && MCP_PAGES.includes(realPath)) {
          return false;
        }

        return API_PATHS.some((path) => realPath.startsWith(path));
      },
      // Decides what path to send to the backend.
      // when a prefix is configured, we again strip it before sending it.
      proxyReqPathResolver: function (req) {
        // Use req.originalUrl (not req.path) to preserve query strings.
        if (api_base_path && req.path.startsWith(api_base_path + "/")) {
          return req.originalUrl.replace(api_base_path, "") || "/";
        }

        return req.originalUrl;
      },
      // MCP OAuth requires the backend to know the original public-facing host and
      // scheme so that well-known metadata URLs match what the client expects.
      proxyReqOptDecorator: function (proxyReqOpts, srcReq) {
        proxyReqOpts.headers["X-Forwarded-Host"] = srcReq.headers.host;
        proxyReqOpts.headers["X-Forwarded-Proto"] =
          srcReq.headers["x-forwarded-proto"] || srcReq.protocol;
        return proxyReqOpts;
      },
      limit: max_request_body_size,
    }),
  );

  const perfLogs = !!process.env.PERFORMANCE_LOGS;
  server.all(/(.*)/, (req, res) => {
    // TODO: remove this if with the log after analysis
    if (perfLogs && req.path.includes("/_next/data/")) {
      const start = performance.now();
      res.on("finish", () => {
        console.log(
          `[server] ${req.path} total: ${(performance.now() - start).toFixed(1)}ms`,
        );
      });
    }
    // Express 5 exposes req.query as a getter only, but Next.js assigns to it for API routes.
    Object.defineProperty(req, "query", {
      value: req.query,
      writable: true,
      configurable: true,
      enumerable: true,
    });
    handle(req, res);
  });

  server.listen(port, () => {
    console.log(`> Ready on http://localhost:${port}`);
  });
});
