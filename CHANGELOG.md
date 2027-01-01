# Changelog

## [5.28.0](https://github.com/BLSQ/openhexa-app/compare/5.27.1...5.28.0) (2027-01-01)


### Features

* workspace scoped tokens step 1 - groundwork (HEXA-1972) ([#2425](https://github.com/BLSQ/openhexa-app/issues/2425)) ([8dfc0d5](https://github.com/BLSQ/openhexa-app/commit/8dfc0d5b0fffe878aba74c4d635fa9edb65d2bc8))


### Bug Fixes

* **frontend:** make req.query writable for Next.js API routes ([#2424](https://github.com/BLSQ/openhexa-app/issues/2424)) ([1fee9ea](https://github.com/BLSQ/openhexa-app/commit/1fee9eaa592ab28df9d5a7570b018f8d33c55421))

## [5.27.1](https://github.com/BLSQ/openhexa-app/compare/5.27.0...5.27.1) (2026-12-24)


### Bug Fixes

* **connections:** accept connection fields sent without a value ([#2422](https://github.com/BLSQ/openhexa-app/issues/2422)) ([2494b92](https://github.com/BLSQ/openhexa-app/commit/2494b927267766f35715e244cee023585a147c00))

## [5.27.0](https://github.com/BLSQ/openhexa-app/compare/5.26.1...5.27.0) (2026-12-23)


### Features

* **connections:** hide connection secret fields in UI (HEXA-1986) ([#2382](https://github.com/BLSQ/openhexa-app/issues/2382)) ([56cf0b6](https://github.com/BLSQ/openhexa-app/commit/56cf0b6689ecc77bf89bf284b6d6073f6a43d1d3))
* **connections:** hide connection secrets from API layer (HEXA-1986) (HEXA-2031) ([#2403](https://github.com/BLSQ/openhexa-app/issues/2403)) ([539ca69](https://github.com/BLSQ/openhexa-app/commit/539ca691ae9d0c0e0184bb5185c3a697c8912e81))
* **notebooks:** notebook tokens per session (HEXA-1986) ([#2383](https://github.com/BLSQ/openhexa-app/issues/2383)) ([057926f](https://github.com/BLSQ/openhexa-app/commit/057926f49a2a8cc7509f88a47f9eaa81224aecd3))


### Bug Fixes

* automatic account creation and signup for Google users (HEXA-1970) ([#2324](https://github.com/BLSQ/openhexa-app/issues/2324)) ([d424b85](https://github.com/BLSQ/openhexa-app/commit/d424b8510027309693d22ddfe79ad3b618a7b986))
* **data-studio:** protect the SQL of public queries (HEXA-2034) ([#2421](https://github.com/BLSQ/openhexa-app/issues/2421)) ([98bf2af](https://github.com/BLSQ/openhexa-app/commit/98bf2af68ad9e6a1f96a7c2a7ffddf7ac6c5a74f))
* follow PostgreSQL quoting rules in the single-statement guard (HEXA-2040) ([#2420](https://github.com/BLSQ/openhexa-app/issues/2420)) ([4487dff](https://github.com/BLSQ/openhexa-app/commit/4487dff0e269681946614df15441f6a13316de55))
* keep user-supplied refs and paths inside the web app's Forgejo repository(HEXA-2038) ([#2401](https://github.com/BLSQ/openhexa-app/issues/2401)) ([397662b](https://github.com/BLSQ/openhexa-app/commit/397662ba469f97ef3d7eb697e0890f77eaa357de))
* **mcp:** accept only the MCP scope on the MCP consent screen (HEXA-2037) ([#2414](https://github.com/BLSQ/openhexa-app/issues/2414)) ([51d3ddf](https://github.com/BLSQ/openhexa-app/commit/51d3ddf8e6aacfde6c0055827c9d328b098ac6be))
* read repositories on behalf of users with a read-only Forgejo token ([#2404](https://github.com/BLSQ/openhexa-app/issues/2404)) ([2b77c28](https://github.com/BLSQ/openhexa-app/commit/2b77c28e04192f5d7080895f333706679cf46abf))
* reject negative maxRows in executeSQL (HEXA-2039) ([#2418](https://github.com/BLSQ/openhexa-app/issues/2418)) ([0c05c15](https://github.com/BLSQ/openhexa-app/commit/0c05c153aff73bb42d8d248ed204af49ca91ed1f))
* show HTML in markdown descriptions as text in the editor ([#2397](https://github.com/BLSQ/openhexa-app/issues/2397)) ([a50f857](https://github.com/BLSQ/openhexa-app/commit/a50f857307319b730a83e3033a1d9285320b336e))
* **webapps:** take web apps offline when their workspace is archived (HEXA-2041) ([#2413](https://github.com/BLSQ/openhexa-app/issues/2413)) ([bbe7d69](https://github.com/BLSQ/openhexa-app/commit/bbe7d69f5f51d67495975f5687fe7f553acee933))

## [5.26.1](https://github.com/BLSQ/openhexa-app/compare/5.26.0...5.26.1) (2026-12-19)


### Bug Fixes

* keep organization slugs within Forgejo's 40-character limit ([#2378](https://github.com/BLSQ/openhexa-app/issues/2378)) ([c1ca8f1](https://github.com/BLSQ/openhexa-app/commit/c1ca8f18a7327b510f7733ffb99f5c32a4018991))
* markdown html processing ([#2387](https://github.com/BLSQ/openhexa-app/issues/2387)) ([e2764e3](https://github.com/BLSQ/openhexa-app/commit/e2764e3c77cf3479d8ea950d91597a705296b63a))

## [5.26.0](https://github.com/BLSQ/openhexa-app/compare/5.25.0...5.26.0) (2026-12-17)


### Features

* **airflow dag:** dag token salt + remove pipelineToken mutation ([#2345](https://github.com/BLSQ/openhexa-app/issues/2345)) ([d3f9367](https://github.com/BLSQ/openhexa-app/commit/d3f93677940568c9f0655dc1168e608312d09ebc))
* **graphql:** require login on every root GraphQL field unless marked [@public](https://github.com/public) ([#2362](https://github.com/BLSQ/openhexa-app/issues/2362)) ([a9d0603](https://github.com/BLSQ/openhexa-app/commit/a9d0603475637c692bf330210204e44d066443b8))
* require 2FA for superusers (HEXA-1995) ([#2366](https://github.com/BLSQ/openhexa-app/issues/2366)) ([3dee804](https://github.com/BLSQ/openhexa-app/commit/3dee80429e4126d15adb9fb0122a72e8e7ed356f))
* restrict signup to an allowlist of email domains(HEXA-1989) ([#2361](https://github.com/BLSQ/openhexa-app/issues/2361)) ([6de1010](https://github.com/BLSQ/openhexa-app/commit/6de1010c659b0a8a518adeeed7f6b645fcff85e7))
* **security events:** Security events records (HEXA-1985) ([#2349](https://github.com/BLSQ/openhexa-app/issues/2349)) ([7eca75b](https://github.com/BLSQ/openhexa-app/commit/7eca75b625e5102546e7b80589c3e89a018af4d9))
* support HTTP range requests on file and dataset downloads (HEXA-1834) ([#2304](https://github.com/BLSQ/openhexa-app/issues/2304)) ([4b689a8](https://github.com/BLSQ/openhexa-app/commit/4b689a8084ec6d8a2dc5c3c268e8563d3060d638))


### Bug Fixes

* block disposable emails in invitations ([#2368](https://github.com/BLSQ/openhexa-app/issues/2368)) ([28f523a](https://github.com/BLSQ/openhexa-app/commit/28f523aee09383a93478909c78fc112b297b7eef))
* **ci:** rebuild the docs venv when Python changes ([#2369](https://github.com/BLSQ/openhexa-app/issues/2369)) ([1dc3694](https://github.com/BLSQ/openhexa-app/commit/1dc369423ae0292de7725f936a1cb30f38f5872b))
* workspacetoken usage admin page (HEXA-1994) ([#2363](https://github.com/BLSQ/openhexa-app/issues/2363)) ([c27809c](https://github.com/BLSQ/openhexa-app/commit/c27809cf43a198602d1aad4934c5a2563f780a75))
* **graphql:** check access on workspace, web app and organization fields ([6a8f4e2](https://github.com/BLSQ/openhexa-app/commit/6a8f4e2ceaeec2a139005321034ac30f414ee9dc))
* **user_management:** list a member's workspaces only to those who can see them ([6a8f4e2](https://github.com/BLSQ/openhexa-app/commit/6a8f4e2ceaeec2a139005321034ac30f414ee9dc))
* **webapps:** answer 404 on web app pages outside the user's workspaces ([6a8f4e2](https://github.com/BLSQ/openhexa-app/commit/6a8f4e2ceaeec2a139005321034ac30f414ee9dc))
* **webapps:** keep preview URLs for the workspace of the web app ([6a8f4e2](https://github.com/BLSQ/openhexa-app/commit/6a8f4e2ceaeec2a139005321034ac30f414ee9dc))
* dataset sharing bug ([6a8f4e2](https://github.com/BLSQ/openhexa-app/commit/6a8f4e2ceaeec2a139005321034ac30f414ee9dc))
* require 2FA for pipeline updates ([6a8f4e2](https://github.com/BLSQ/openhexa-app/commit/6a8f4e2ceaeec2a139005321034ac30f414ee9dc))
* require 2FA for saved queries ([6a8f4e2](https://github.com/BLSQ/openhexa-app/commit/6a8f4e2ceaeec2a139005321034ac30f414ee9dc))
* resuming file uploads ([6a8f4e2](https://github.com/BLSQ/openhexa-app/commit/6a8f4e2ceaeec2a139005321034ac30f414ee9dc))

## [5.25.0](https://github.com/BLSQ/openhexa-app/compare/5.24.2...5.25.0) (2026-12-08)


### Features

* **accessmod:** extra security and limits for accessmod readers (HEXA-1982) ([#2344](https://github.com/BLSQ/openhexa-app/issues/2344)) ([4f0c9da](https://github.com/BLSQ/openhexa-app/commit/4f0c9da24a817b245838e0e3ead70d14848041e8))
* add filters and search to several Django admin pages ([#2247](https://github.com/BLSQ/openhexa-app/issues/2247)) ([84ad1c7](https://github.com/BLSQ/openhexa-app/commit/84ad1c7f275f46a1f2b2e9fa4ed9e2825a326801))
* **dataset:** public link to datasets (HEXA-1791) ([#2282](https://github.com/BLSQ/openhexa-app/issues/2282)) ([cbac8bc](https://github.com/BLSQ/openhexa-app/commit/cbac8bccd86a12acde44adfa05c68eae7e22367a))
* duplicate workspaces (HEXA-1705) ([#2252](https://github.com/BLSQ/openhexa-app/issues/2252)) ([dd9d9c3](https://github.com/BLSQ/openhexa-app/commit/dd9d9c31a7381d19da7137b3bf2a3a6412497d3d))
* rotate workspace database passwords and support ENCRYPTION_KEY rotation (HEXA-1983) ([#2343](https://github.com/BLSQ/openhexa-app/issues/2343)) ([b3e5425](https://github.com/BLSQ/openhexa-app/commit/b3e54252108f20a84289ed7fc9ff1e167762f1f8))


### Bug Fixes

* **templates:** check workspace access on objects reached through a template ([#2342](https://github.com/BLSQ/openhexa-app/issues/2342)) ([e8e1c5f](https://github.com/BLSQ/openhexa-app/commit/e8e1c5f438de9d8fb26c1f94678fa59cf2d677d3))

## [5.24.2](https://github.com/BLSQ/openhexa-app/compare/5.24.1...5.24.2) (2026-12-03)


### Bug Fixes

* issues in sign in/up with Google (HEXA-1958) ([#2310](https://github.com/BLSQ/openhexa-app/issues/2310)) ([bc51d00](https://github.com/BLSQ/openhexa-app/commit/bc51d00f502c1841c17013958d4ba0cb6e589f38))
* redirect directly for some MCP clients ([#2313](https://github.com/BLSQ/openhexa-app/issues/2313)) ([8787494](https://github.com/BLSQ/openhexa-app/commit/8787494f9ac65f3359eca0e265097227cb67996a))

## [5.24.1](https://github.com/BLSQ/openhexa-app/compare/5.24.0...5.24.1) (2026-12-02)


### Bug Fixes

* MCP for Claude desktop app ([#2306](https://github.com/BLSQ/openhexa-app/issues/2306)) ([82ee4b9](https://github.com/BLSQ/openhexa-app/commit/82ee4b9fe656f80328a8a7ca8f442925a6410839))

## [5.24.0](https://github.com/BLSQ/openhexa-app/compare/5.23.0...5.24.0) (2026-12-02)


### Features

* **analytics:** add organization context to Mixpanel user profiles and events ([#2287](https://github.com/BLSQ/openhexa-app/issues/2287)) ([ec02718](https://github.com/BLSQ/openhexa-app/commit/ec0271809bfdacca6704972e7ea4367961604fa4))
* **analytics:** track workspace, connection, webapp, and dataset visibility events ([#2286](https://github.com/BLSQ/openhexa-app/issues/2286)) ([83ef890](https://github.com/BLSQ/openhexa-app/commit/83ef8905c4739d63a4efe113ed6aaaffec8648c9))
* **analytics:** wire data-mp-no-record privacy hook and remove unused pageView ([#2288](https://github.com/BLSQ/openhexa-app/issues/2288)) ([8418b57](https://github.com/BLSQ/openhexa-app/commit/8418b572abdbbd222662a86ff42842ebb357060f))
* enable block ai on workspace (HEXA-1918) ([#2265](https://github.com/BLSQ/openhexa-app/issues/2265)) ([aff65d8](https://github.com/BLSQ/openhexa-app/commit/aff65d89bdf7ac562ad5c118f61fdbb93752999a))
* sign in/up with Google (HEXA-1958) ([#2272](https://github.com/BLSQ/openhexa-app/issues/2272)) ([19e4d80](https://github.com/BLSQ/openhexa-app/commit/19e4d80437cc761f43d14b38dd7cf1ea050e8daa))


### Bug Fixes

* **analytics:** reset Mixpanel identity and stop replay on logout ([#2289](https://github.com/BLSQ/openhexa-app/issues/2289)) ([35e6900](https://github.com/BLSQ/openhexa-app/commit/35e69006ab271268994d534202f978b891298a12))
* check if user is active for webapp tokens ([#2296](https://github.com/BLSQ/openhexa-app/issues/2296)) ([506cd78](https://github.com/BLSQ/openhexa-app/commit/506cd78a191fa105f1aeafb0d79d3c989068044b))
* use token auth with forgejo (HEXA-1960) ([#2298](https://github.com/BLSQ/openhexa-app/issues/2298)) ([39c1585](https://github.com/BLSQ/openhexa-app/commit/39c15859f309644f9d6488577a48d8fa927bd54b))

## [5.23.0](https://github.com/BLSQ/openhexa-app/compare/5.22.2...5.23.0) (2026-11-27)


### Features

* Add a Playwright test suite to test demo ahead of a release ([#2237](https://github.com/BLSQ/openhexa-app/issues/2237)) ([1b415eb](https://github.com/BLSQ/openhexa-app/commit/1b415ebecabacb0243175159bd2edb3124b6aa1e))
* auto create account when signing up via console (HEXA-1875) (HEXA-1892) ([#2250](https://github.com/BLSQ/openhexa-app/issues/2250)) ([ca45c1e](https://github.com/BLSQ/openhexa-app/commit/ca45c1e332a22fe0e74306129abf317427281c06))
* **dataset:** making a dataset public via frontend (HEXA-1791) ([#2238](https://github.com/BLSQ/openhexa-app/issues/2238)) ([3fcfecd](https://github.com/BLSQ/openhexa-app/commit/3fcfecd76a00ee7753f724e3191bc0837a134843))
* getting started video when no workspace in organisation(HEXA-1890) ([#2249](https://github.com/BLSQ/openhexa-app/issues/2249)) ([0156b6d](https://github.com/BLSQ/openhexa-app/commit/0156b6dd391d3085c96af95cede610074eb6b00f))
* **mcp:** restrict read_file to source code files ([#2280](https://github.com/BLSQ/openhexa-app/issues/2280)) ([e36c4d0](https://github.com/BLSQ/openhexa-app/commit/e36c4d00a5fcf31dbcb7eacd3c9ee406ab4ef930))
* plan expiration banners for organisation admins(HEXA-1981) ([#2233](https://github.com/BLSQ/openhexa-app/issues/2233)) ([b2dc678](https://github.com/BLSQ/openhexa-app/commit/b2dc6784f57c95b85976213c2ff34bddce12de00))


### Bug Fixes

* add (.md, .markdown, .rst, .rmd, .qmd) ([#2281](https://github.com/BLSQ/openhexa-app/issues/2281)) ([fc39930](https://github.com/BLSQ/openhexa-app/commit/fc39930795ee900020cb8c68e032067395bd5b48))
* create your own organization place and URL (HEXA-1957) ([#2264](https://github.com/BLSQ/openhexa-app/issues/2264)) ([ba71824](https://github.com/BLSQ/openhexa-app/commit/ba7182471dbbe18c318d7841b83d89e04b5a4768))
* document oh sdk r package in docs (HEXA-1961) ([#2283](https://github.com/BLSQ/openhexa-app/issues/2283)) ([4df8d39](https://github.com/BLSQ/openhexa-app/commit/4df8d397d11f95fd6f68462de2da515f1d21c118))
* making a resource public requires the same permission everywhere (HEXA-1848) ([#2248](https://github.com/BLSQ/openhexa-app/issues/2248)) ([ebc24a3](https://github.com/BLSQ/openhexa-app/commit/ebc24a38df324d54bc18887d9bafb0adcf068edc))
* MCP OAuth for Mistral Vibe (HEXA-1911) ([#2251](https://github.com/BLSQ/openhexa-app/issues/2251)) ([3952e05](https://github.com/BLSQ/openhexa-app/commit/3952e05d46630c81aaa6cc87678440e9a38bbdd3))
* save as new button fix ([#2244](https://github.com/BLSQ/openhexa-app/issues/2244)) ([c2403b3](https://github.com/BLSQ/openhexa-app/commit/c2403b3dd7e29666146689df22d257f976384b39))

## [5.22.2](https://github.com/BLSQ/openhexa-app/compare/5.22.1...5.22.2) (2026-11-17)


### Bug Fixes

* ensure permission for deleting public saved query ([#2242](https://github.com/BLSQ/openhexa-app/issues/2242)) ([2aa9564](https://github.com/BLSQ/openhexa-app/commit/2aa9564a7d71824edf171106f142ec433d852d6c))
* public web apps can read files of the public folder (HEXA-1902) ([#2241](https://github.com/BLSQ/openhexa-app/issues/2241)) ([e00ca90](https://github.com/BLSQ/openhexa-app/commit/e00ca905eb4d1b458a1de168b6976d30102b5d2a))

## [5.22.1](https://github.com/BLSQ/openhexa-app/compare/5.22.0...5.22.1) (2026-11-16)


### Bug Fixes

* CSRF verification failed in MCP demo (HEXA-1899) ([#2239](https://github.com/BLSQ/openhexa-app/issues/2239)) ([0634549](https://github.com/BLSQ/openhexa-app/commit/06345497e469bde751347585ea5f258ecf619264))

## [5.22.0](https://github.com/BLSQ/openhexa-app/compare/5.21.0...5.22.0) (2026-11-13)


### Features

* allow profiling pipeline runs with a time heatmap in code + flamegraph (HEXA-1814) ([#2215](https://github.com/BLSQ/openhexa-app/issues/2215)) ([1d584fe](https://github.com/BLSQ/openhexa-app/commit/1d584fe1756d3e9fb93d1014358292dbab994553))
* data studio cache policy (HEXA-1851) ([#2224](https://github.com/BLSQ/openhexa-app/issues/2224)) ([2a89321](https://github.com/BLSQ/openhexa-app/commit/2a8932140748123776e694e2c86f5f99c8ff748d))
* **dataset:** making a dataset public via backend/graphql (HEXA-1791) ([#2211](https://github.com/BLSQ/openhexa-app/issues/2211)) ([8cc1d89](https://github.com/BLSQ/openhexa-app/commit/8cc1d898ce02e73e757c4c97f51716ac673bbf32))
* let the assistant inspect pipeline runs (HEXA-1866) ([#2228](https://github.com/BLSQ/openhexa-app/issues/2228)) ([deaad15](https://github.com/BLSQ/openhexa-app/commit/deaad159e52716b9e7560decdba968bf239a8a72))
* public folder in the workspace filesystem (HEXA-1792) ([#2222](https://github.com/BLSQ/openhexa-app/issues/2222)) ([1c507a7](https://github.com/BLSQ/openhexa-app/commit/1c507a73304d938efc45af749ec1e20fd3158a86))
* public saved queries(HEXA-1830) ([#2191](https://github.com/BLSQ/openhexa-app/issues/2191)) ([eed2260](https://github.com/BLSQ/openhexa-app/commit/eed2260a3126b86e97fd394632203a19ebd4dc83))
* return the owner invitation link from createOrganization (HEXA-1875) ([#2223](https://github.com/BLSQ/openhexa-app/issues/2223)) ([4b7d0b0](https://github.com/BLSQ/openhexa-app/commit/4b7d0b02165094650c539a5a395297789d16de9f))
* send an invite email in a selected language(HEXA-1633) ([#2229](https://github.com/BLSQ/openhexa-app/issues/2229)) ([a791280](https://github.com/BLSQ/openhexa-app/commit/a7912802d951379840b119c63ba6b86ab0275800))


### Bug Fixes

* MCP permission page for organizations (HEXA-1896)([#2235](https://github.com/BLSQ/openhexa-app/issues/2235)) ([baed822](https://github.com/BLSQ/openhexa-app/commit/baed8228d6f5ee04a550a7f670140181b06444cb))
* MCP permission refusal should show a meaningful message (HEXA-1882) ([#2234](https://github.com/BLSQ/openhexa-app/issues/2234)) ([ccc2f7b](https://github.com/BLSQ/openhexa-app/commit/ccc2f7b637c18253462f347c140e64f91909d46d))
* permissions and overall auth issue (HEXA-1881)  ([#2230](https://github.com/BLSQ/openhexa-app/issues/2230)) ([d5ee898](https://github.com/BLSQ/openhexa-app/commit/d5ee89824ed118c309a1f55cfa611038ee139f77))
* permissions and overall auth issue (second pass)(HEXA-1895) ([#2231](https://github.com/BLSQ/openhexa-app/issues/2231)) ([44d2f9d](https://github.com/BLSQ/openhexa-app/commit/44d2f9daa4d0d8b43dad781605f406bb7b5d3771))
* public web apps can call the GQL proxy (HEXA-1847) ([#2221](https://github.com/BLSQ/openhexa-app/issues/2221)) ([b63c267](https://github.com/BLSQ/openhexa-app/commit/b63c267b415278809f7a772fe9192c15054a3d0a))
* public web apps should be embeddable (HEXA-1876) ([#2220](https://github.com/BLSQ/openhexa-app/issues/2220)) ([9e52f76](https://github.com/BLSQ/openhexa-app/commit/9e52f76d4669d2f1c7df9b1b2dd8345bca929efa))
* read write permission scope by default ([#2225](https://github.com/BLSQ/openhexa-app/issues/2225)) ([4b71bfb](https://github.com/BLSQ/openhexa-app/commit/4b71bfb9ddf2bc4445247880b5a7e9623288599b))

## [5.21.0](https://github.com/BLSQ/openhexa-app/compare/5.20.2...5.21.0) (2026-11-05)


### Features

* add the copying of web apps to the duplication script (HEXA-1716) ([#2079](https://github.com/BLSQ/openhexa-app/issues/2079)) ([8dc4a1c](https://github.com/BLSQ/openhexa-app/commit/8dc4a1cb6023992bfeac8a70c77217e6cba8be9f))
* Allow injecting template parameters into saved queries (HEXA-1793 part 2) ([#2130](https://github.com/BLSQ/openhexa-app/issues/2130)) ([08c0c7f](https://github.com/BLSQ/openhexa-app/commit/08c0c7f23e2774f53a104368eb21645fc4035992))
* confirm before making a web app public (HEXA-1616) ([#2210](https://github.com/BLSQ/openhexa-app/issues/2210)) ([78acbe9](https://github.com/BLSQ/openhexa-app/commit/78acbe99c606ec3495b1734b925eecda235caa6a))
* **dataset:** add unique public slug (HEXA-1839) ([#2190](https://github.com/BLSQ/openhexa-app/issues/2190)) ([d797475](https://github.com/BLSQ/openhexa-app/commit/d797475a4eea1a7a46a5445242d9de4ff79337e4))
* nudge web apps towards MapLibre and the Martin tile server (HEXA-1837) ([#2214](https://github.com/BLSQ/openhexa-app/issues/2214)) ([1d81616](https://github.com/BLSQ/openhexa-app/commit/1d816164cbdcfabdcc29fa81b0d3fc49ea59ec07))
* surgical file reading tools (HEXA-1758) ([#2152](https://github.com/BLSQ/openhexa-app/issues/2152)) ([cf238cc](https://github.com/BLSQ/openhexa-app/commit/cf238ccc0d237d5e256d923543cb9f4f13672c6b))


### Bug Fixes

* add URL to OPENHEXA env to easily find the source webapp in OH ([#2180](https://github.com/BLSQ/openhexa-app/issues/2180)) ([d64fbff](https://github.com/BLSQ/openhexa-app/commit/d64fbff8dce41a4a399c9ddee63b8be41637d2a2))
* improve error message and disable button when org user limit is reached ([#2198](https://github.com/BLSQ/openhexa-app/issues/2198)) ([6112e6b](https://github.com/BLSQ/openhexa-app/commit/6112e6bfaf5ed6aa957b615538eed91082501a74))
* little UI glitch on the MCP permissions page for FR users (HEXA-1859) ([#2177](https://github.com/BLSQ/openhexa-app/issues/2177)) ([399e64d](https://github.com/BLSQ/openhexa-app/commit/399e64d7fce6703c08105679ff447c948764df28))
* long filenames hide the code section (HEXA-1856) ([#2160](https://github.com/BLSQ/openhexa-app/issues/2160)) ([a19b224](https://github.com/BLSQ/openhexa-app/commit/a19b224107e590b5451355862ef0e7578ccc2ca9))
* MCP permissions page should separate workspace by orgs to unlock selecting workspace by org (HEXA-1860) ([#2192](https://github.com/BLSQ/openhexa-app/issues/2192)) ([3ed0ead](https://github.com/BLSQ/openhexa-app/commit/3ed0ead86b63ae630d5834687b9e421e5bb560e9))
* remove the attribution from the map to prevent overlapping(HEXA-1803) ([#2150](https://github.com/BLSQ/openhexa-app/issues/2150)) ([a87ec98](https://github.com/BLSQ/openhexa-app/commit/a87ec98197f5379cc2d26f61c14a9f36479ef5bf))
* search saved queries by slug too (HEXA-1836) ([#2213](https://github.com/BLSQ/openhexa-app/issues/2213)) ([767d103](https://github.com/BLSQ/openhexa-app/commit/767d103f6ccd417afd4e00346f216f036936a55d))
* space issue in combobox (HEXA-1857)([#2157](https://github.com/BLSQ/openhexa-app/issues/2157)) ([7a7f183](https://github.com/BLSQ/openhexa-app/commit/7a7f183112b17bec7039433980f889833d968d2b))
* webapps in worktrees ([#2181](https://github.com/BLSQ/openhexa-app/issues/2181)) ([bb9a0ea](https://github.com/BLSQ/openhexa-app/commit/bb9a0ea072b65457737241f40f052787dc2b0d81))

## [5.20.2](https://github.com/BLSQ/openhexa-app/compare/5.20.1...5.20.2) (2026-10-21)


### Miscellaneous Chores

* release 5.20.2 ([8ebd7e7](https://github.com/BLSQ/openhexa-app/commit/8ebd7e73fa33a66171101487e5dce71dc3566203))

## [5.20.1](https://github.com/BLSQ/openhexa-app/compare/5.20.0...5.20.1) (2026-10-20)


### Bug Fixes

* graphql proxy more lenient (HEXA-1790) ([#2153](https://github.com/BLSQ/openhexa-app/issues/2153)) ([d46da5d](https://github.com/BLSQ/openhexa-app/commit/d46da5d73de7cbdbae7abf89f71deffb91628680))
* prevent  sql editor from treating comments as additional statements(HEXA-1802) ([#2149](https://github.com/BLSQ/openhexa-app/issues/2149)) ([b88ccbd](https://github.com/BLSQ/openhexa-app/commit/b88ccbdf89cfbe17134d686db47056c14963361f))
* webapps scopes revised - non graphql proxy related (HEXA-1790) ([#2122](https://github.com/BLSQ/openhexa-app/issues/2122)) ([afb12bd](https://github.com/BLSQ/openhexa-app/commit/afb12bda470b42b304b78e9d59e191b83c8eb282))

## [5.20.0](https://github.com/BLSQ/openhexa-app/compare/5.19.1...5.20.0) (2026-10-14)


### Features

* creating web application with assistant ([#2101](https://github.com/BLSQ/openhexa-app/issues/2101)) ([79ca186](https://github.com/BLSQ/openhexa-app/commit/79ca1864efddff3b7600f2e88a5e41e5762f35bf))
* database copying support for workspace copier(HEXA-1717) ([#2094](https://github.com/BLSQ/openhexa-app/issues/2094)) ([8a4183f](https://github.com/BLSQ/openhexa-app/commit/8a4183fc4f39ac7567ee0cd1ec6f723b96949745))
* deterministic evals for pipeline creation ([#2063](https://github.com/BLSQ/openhexa-app/issues/2063)) ([74876cd](https://github.com/BLSQ/openhexa-app/commit/74876cd53dc87df52316986091ec7d593a0581c9))
* make the MCP tools access permission more granular (HEXA-1744) ([#2076](https://github.com/BLSQ/openhexa-app/issues/2076)) ([509a0ee](https://github.com/BLSQ/openhexa-app/commit/509a0ee83a06418d1307bc52311e74fb051a5d9a))
* Saved queries pagination and ordering (part one of HEXA-1793) ([#2074](https://github.com/BLSQ/openhexa-app/issues/2074)) ([18ddcaf](https://github.com/BLSQ/openhexa-app/commit/18ddcaf7d586d9ffb4244ea537cbfb36f5c1bb11))
* webapps scopes revised (HEXA-1790) ([#2105](https://github.com/BLSQ/openhexa-app/issues/2105)) ([8942b02](https://github.com/BLSQ/openhexa-app/commit/8942b0264d2e4dc2c0757529b249458e1cc51141))
* workspace copier, copy optional connection secrets (HEXA-1719) ([#2088](https://github.com/BLSQ/openhexa-app/issues/2088)) ([1277895](https://github.com/BLSQ/openhexa-app/commit/12778956ea4620aa929da455d1afda404568a9c5))
* workspace copy moved to async job ([#2108](https://github.com/BLSQ/openhexa-app/issues/2108)) ([eccdcb1](https://github.com/BLSQ/openhexa-app/commit/eccdcb114056a51ed4dcf48f7a9c3d6d1b9473f2))


### Bug Fixes

* accept null tags in pipeline mutations ([#2133](https://github.com/BLSQ/openhexa-app/issues/2133)) ([2cdf7fe](https://github.com/BLSQ/openhexa-app/commit/2cdf7fee32fc16035bd2702ba5c98a7a793fb448))
* iframe webapps for static webapps (HEXA-1820) ([#2107](https://github.com/BLSQ/openhexa-app/issues/2107)) ([fc16b1e](https://github.com/BLSQ/openhexa-app/commit/fc16b1e9c9cd52c8ac127e1f1a3c79f844c911d2))
* improve PR digest (HEXA-1812) ([#2119](https://github.com/BLSQ/openhexa-app/issues/2119)) ([d3ae1ee](https://github.com/BLSQ/openhexa-app/commit/d3ae1eeea1446c726f0d04b5191f8173b3ec028f))
* JSON formatting in FE ([#2134](https://github.com/BLSQ/openhexa-app/issues/2134)) ([ee97a09](https://github.com/BLSQ/openhexa-app/commit/ee97a09615a9880d91c8275126879811c5eae905))
* only make the saved query name clickable in the list (HEXA-1821) ([#2120](https://github.com/BLSQ/openhexa-app/issues/2120)) ([48316d7](https://github.com/BLSQ/openhexa-app/commit/48316d7a2d8401c079db7cbd7b1b897f6a17dd05))
* show an info message when the pipeline DAG is empty (HEXA-1827)- [#2123](https://github.com/BLSQ/openhexa-app/issues/2123) ([e7222ff](https://github.com/BLSQ/openhexa-app/commit/e7222ff4fd812a876598834f8470153a1a563d25))
* update the docs to nudge users/AI to use the new IASO Client (HEXA-1810) ([#2141](https://github.com/BLSQ/openhexa-app/issues/2141)) ([cffa6dd](https://github.com/BLSQ/openhexa-app/commit/cffa6dd8b5431cdf7b5fb4fa197c2220e140a4ce))
* webapp access issue for users with 2-FA (HEXA-1831) ([#2121](https://github.com/BLSQ/openhexa-app/issues/2121)) ([733810d](https://github.com/BLSQ/openhexa-app/commit/733810dd990e1d975ce00cc5ce23911b0461c0e9))

## [5.19.1](https://github.com/BLSQ/openhexa-app/compare/5.19.0...5.19.1) (2026-10-07)


### Bug Fixes

* keep dataset version on different tabs ([#2109](https://github.com/BLSQ/openhexa-app/issues/2109)) ([c59fe89](https://github.com/BLSQ/openhexa-app/commit/c59fe89dcc05fcb5ab230cc7df45e7e701290205))
* **pipelines:** cap initial zoom of small DAG views ([#2102](https://github.com/BLSQ/openhexa-app/issues/2102)) ([309c4c7](https://github.com/BLSQ/openhexa-app/commit/309c4c7462914a41bbb846736e1639396ff3205a))
* show both view and download buttons for HTML run outputs ([#2103](https://github.com/BLSQ/openhexa-app/issues/2103)) ([c28404d](https://github.com/BLSQ/openhexa-app/commit/c28404d26faf847af9de745b7e948baf9f39b157))
* wiki links and reserved rights dates (HEXA-1823) ([d0a25cc](https://github.com/BLSQ/openhexa-app/commit/d0a25cceabbf7afc69acb31f30c8d37e0e19b512))

## [5.19.0](https://github.com/BLSQ/openhexa-app/compare/5.18.0...5.19.0) (2026-10-01)


### Features

* Add tools for managing saved queries (HEXA-1804) ([#2073](https://github.com/BLSQ/openhexa-app/issues/2073)) ([bb5534e](https://github.com/BLSQ/openhexa-app/commit/bb5534e3aa370be10b3dac1b08bd40809af44b27))
* agents with more flexible providers (HEXA-1809) ([#2065](https://github.com/BLSQ/openhexa-app/issues/2065)) ([be97fe7](https://github.com/BLSQ/openhexa-app/commit/be97fe7085173c8a8d99fed7c3eba29c7f49fe0f))
* Editing agents can make commits with proposed change(Hexa-1743 ) ([#2058](https://github.com/BLSQ/openhexa-app/issues/2058)) ([a566193](https://github.com/BLSQ/openhexa-app/commit/a566193096c8141673b019728c0350d985f5e407))
* log token usage (HEXA-1789) ([#2061](https://github.com/BLSQ/openhexa-app/issues/2061)) ([8034e01](https://github.com/BLSQ/openhexa-app/commit/8034e015881321868e587a89c86f863a56598cce))
* naming agent simpler model (HEXA-1806) ([#2052](https://github.com/BLSQ/openhexa-app/issues/2052)) ([8785e7b](https://github.com/BLSQ/openhexa-app/commit/8785e7b5fc56490f7a41a8c236d4055e1cdd0199))
* saved queries versioning (HEXA-1768) (HEXA-1808) ([#2053](https://github.com/BLSQ/openhexa-app/issues/2053)) ([9ad61bd](https://github.com/BLSQ/openhexa-app/commit/9ad61bd439154b5a5323fcd9ce775a069ea6f0cc))
* show saved query slugs on the frontend (HEXA-1805) ([#2075](https://github.com/BLSQ/openhexa-app/issues/2075)) ([886407c](https://github.com/BLSQ/openhexa-app/commit/886407cf929006e2dc22b3d44ca7c24bad88ab17))
* visualise pipelines with dag ([#2062](https://github.com/BLSQ/openhexa-app/issues/2062)) ([9093280](https://github.com/BLSQ/openhexa-app/commit/9093280b7653bd75f54139bf2e71bbad92658ea7))


### Bug Fixes

* add link to mcp (HEXA-1813) ([#2071](https://github.com/BLSQ/openhexa-app/issues/2071)) ([d57b86c](https://github.com/BLSQ/openhexa-app/commit/d57b86c379f7a184d4fbcbb6938a03c7ec14ca1b))
* Deprecate web app write permissions (HEXA-1815) ([#2087](https://github.com/BLSQ/openhexa-app/issues/2087)) ([c8e8e87](https://github.com/BLSQ/openhexa-app/commit/c8e8e87c00ce7280881b604c2c0d09912c2478c9))
* documentation dev.js links ([#2066](https://github.com/BLSQ/openhexa-app/issues/2066)) ([d0df249](https://github.com/BLSQ/openhexa-app/commit/d0df249e42ac2a5c3557558d257fa36f816222b2))
* handling of scheduling pipeline without default params (HEXA- 1788) ([#2038](https://github.com/BLSQ/openhexa-app/issues/2038)) ([0d94a6c](https://github.com/BLSQ/openhexa-app/commit/0d94a6c1d1e8fe99f71c5db044e24642b1795e77))
* Make DB speed improvements CI/test-only ([#2050](https://github.com/BLSQ/openhexa-app/issues/2050)) ([427ab6b](https://github.com/BLSQ/openhexa-app/commit/427ab6bbcf6691acd7791d72488870ccb159b9ce))
* Race condition with the agent proposal ([#2081](https://github.com/BLSQ/openhexa-app/issues/2081)) ([dc9d103](https://github.com/BLSQ/openhexa-app/commit/dc9d10306c279d9445c029716dddd7fe32ef0c5c))
* type error on Parquet arrays datasets ([#2068](https://github.com/BLSQ/openhexa-app/issues/2068)) ([c8c02e2](https://github.com/BLSQ/openhexa-app/commit/c8c02e2d5f14e11e562db7b46850ec1d24a1cad7))

## [5.18.0](https://github.com/BLSQ/openhexa-app/compare/5.17.0...5.18.0) (2026-09-08)


### Features

* map widget for Data Studio (HEXA-1779) ([#2049](https://github.com/BLSQ/openhexa-app/issues/2049)) ([593310b](https://github.com/BLSQ/openhexa-app/commit/593310bf70728b3b5024797432534ced732b65d0))


### Bug Fixes

* ensure all buckets have the same cors rules (HEXA-1794) ([#2034](https://github.com/BLSQ/openhexa-app/issues/2034)) ([16739d3](https://github.com/BLSQ/openhexa-app/commit/16739d300bda79943edb1a9e0dcb7b74d818bff2))
* improve release notes skill ([#2037](https://github.com/BLSQ/openhexa-app/issues/2037)) ([aec328d](https://github.com/BLSQ/openhexa-app/commit/aec328df295dfa07afd1929c66c3369f813b3262))
* naming agent too strict ([#2016](https://github.com/BLSQ/openhexa-app/issues/2016)) ([da08e62](https://github.com/BLSQ/openhexa-app/commit/da08e62dede2498c92df8e94f7f8e975aaa43b2d))
* Workspace copier small improvements (HEXA-1756) ([#2010](https://github.com/BLSQ/openhexa-app/issues/2010)) ([1354416](https://github.com/BLSQ/openhexa-app/commit/1354416148a5136cc7d25760977b0deb933bea52))

## [5.17.0](https://github.com/BLSQ/openhexa-app/compare/5.16.1...5.17.0) (2026-08-31)


### Features

* Add the workspace description to the agent's base context (HEXA-1795) ([#2036](https://github.com/BLSQ/openhexa-app/issues/2036)) ([29b4264](https://github.com/BLSQ/openhexa-app/commit/29b42643cc7173b15c1f4ae2da8ac3d0d37ecb18))
* allow data studio left and bottom panels to be adjustable(HEXA-1778) ([#2012](https://github.com/BLSQ/openhexa-app/issues/2012)) ([2ab3d94](https://github.com/BLSQ/openhexa-app/commit/2ab3d94fd5cd0514a7aa62b615d0e8493d411fbd))


### Bug Fixes

* attribute issue for unauthenticated error ([#2035](https://github.com/BLSQ/openhexa-app/issues/2035)) ([dcdea38](https://github.com/BLSQ/openhexa-app/commit/dcdea38d1aef0c64b35c6738a6036ca15d1fed68))
* make it possible to delete webapp/pipeline files from UI and webassistant (HEXA-1774) ([#2027](https://github.com/BLSQ/openhexa-app/issues/2027)) ([af42ce1](https://github.com/BLSQ/openhexa-app/commit/af42ce1237146ede1010fe765369fa332db0cb33))
* too much data for declared Content-Length ([#2033](https://github.com/BLSQ/openhexa-app/issues/2033)) ([6491ecb](https://github.com/BLSQ/openhexa-app/commit/6491ecbec2a0bc58cdc341603e69ed56c46bed98))
* unit tests leak database tables (HEXA-1785) ([#2014](https://github.com/BLSQ/openhexa-app/issues/2014)) ([76b172f](https://github.com/BLSQ/openhexa-app/commit/76b172f7f1f12307409b8deed1744a53e491cfac))

## [5.16.1](https://github.com/BLSQ/openhexa-app/compare/5.16.0...5.16.1) (2026-08-27)


### Bug Fixes

* Flicker on workspace tags modal + small mistake on documentation ([#2030](https://github.com/BLSQ/openhexa-app/issues/2030)) ([c2c8b04](https://github.com/BLSQ/openhexa-app/commit/c2c8b04422876e7a789737bc7b197f92fb589600))
* improve webapps for big files (HEXA-1745) ([#2007](https://github.com/BLSQ/openhexa-app/issues/2007)) ([7268117](https://github.com/BLSQ/openhexa-app/commit/72681179c930f0a14e49847ec2c90ae8f685efd8))

## [5.16.0](https://github.com/BLSQ/openhexa-app/compare/5.15.0...5.16.0) (2026-08-25)


### Features

* account settings - add workspace tokens (HEXA-1754) ([#2000](https://github.com/BLSQ/openhexa-app/issues/2000)) ([ee76d48](https://github.com/BLSQ/openhexa-app/commit/ee76d4863a6cfd2bd370db29b86bb71550151d80))
* add tags to workspace by admins(HEXA-1726) ([#1989](https://github.com/BLSQ/openhexa-app/issues/1989)) ([8e4be5c](https://github.com/BLSQ/openhexa-app/commit/8e4be5c2090b99502c5c9b6bc3d580f420036b81))
* add the copying of datasets to the duplication script (HEXA-1715) ([#2001](https://github.com/BLSQ/openhexa-app/issues/2001)) ([e358bb5](https://github.com/BLSQ/openhexa-app/commit/e358bb529381a140f2ae0cb50520c6a9cf257ae1))
* data studio csv download (HEXA-1712) ([#1918](https://github.com/BLSQ/openhexa-app/issues/1918)) ([5b4e205](https://github.com/BLSQ/openhexa-app/commit/5b4e205c746381289d31a8660fb28d59ef5dce2c))
* Graphql endpoint that allows execution ofsaved queries(HEXA-1763) ([#1998](https://github.com/BLSQ/openhexa-app/issues/1998)) ([86fbb6b](https://github.com/BLSQ/openhexa-app/commit/86fbb6b2413503ed4bbe52c4db91cea529ac6fcd))
* instrument "powered by openhexa" banner (HEXA-1759) ([#1967](https://github.com/BLSQ/openhexa-app/issues/1967)) ([5a35e56](https://github.com/BLSQ/openhexa-app/commit/5a35e568e2a16cc6de69064afd502ceb4f293d8a))
* Make workspace copy script idempotent + file copy improvements (HEXA-1755) ([#1937](https://github.com/BLSQ/openhexa-app/issues/1937)) ([b506ce4](https://github.com/BLSQ/openhexa-app/commit/b506ce484906c936a65ed82e07413e75c963c3e3))
* saved query can only be retrieved by workspace ([#1979](https://github.com/BLSQ/openhexa-app/issues/1979)) ([00c6137](https://github.com/BLSQ/openhexa-app/commit/00c6137b9f8139f165c4aa8b7a32248969b9531a))
* saved query on delete policy (HEXA-1749) ([#2003](https://github.com/BLSQ/openhexa-app/issues/2003)) ([4d51d35](https://github.com/BLSQ/openhexa-app/commit/4d51d357fc24ba51754801e0ccb2f4b69f0b736a))
* saved query visibility (HEXA-1749) ([#1986](https://github.com/BLSQ/openhexa-app/issues/1986)) ([24346b6](https://github.com/BLSQ/openhexa-app/commit/24346b6e88a35b0e3bd3886eef46e4d1a4529280))
* sql editor render widgets when columns adhere to specific format ([#1985](https://github.com/BLSQ/openhexa-app/issues/1985)) ([2607172](https://github.com/BLSQ/openhexa-app/commit/260717223c63f046de9d33b58685646f3dad768b))


### Bug Fixes

* documentation for webapps ([#2021](https://github.com/BLSQ/openhexa-app/issues/2021)) ([f7bbf1a](https://github.com/BLSQ/openhexa-app/commit/f7bbf1a537e9e4d666dede95f5e91f9509c39b6e))
* git webapp clone sometimes directing users to Github (HEXA-1745) ([#2008](https://github.com/BLSQ/openhexa-app/issues/2008)) ([3790e22](https://github.com/BLSQ/openhexa-app/commit/3790e22d8e939410922fa943eae73553fcb5b331))
* organization id lookup failing ([31845e5](https://github.com/BLSQ/openhexa-app/commit/31845e548a2d054116a3fc0bf8e557d094ec5ec0))
* Pipeline run states in webapps documentation ([#2017](https://github.com/BLSQ/openhexa-app/issues/2017)) ([3d9e532](https://github.com/BLSQ/openhexa-app/commit/3d9e53222aaa805500a58c2c6719c4a6dbf8a9df))
* Set tool limit to 30, 10 was too low ([#2015](https://github.com/BLSQ/openhexa-app/issues/2015)) ([ce3361f](https://github.com/BLSQ/openhexa-app/commit/ce3361f6ebd3a2479a319c5e515691358d9f9217))
* UI of navbar with limited width (HEXA-1750) ([#2011](https://github.com/BLSQ/openhexa-app/issues/2011)) ([88f10ad](https://github.com/BLSQ/openhexa-app/commit/88f10ada63a7abf77a8fada7633b7b579f4d68a5))

## [5.15.0](https://github.com/BLSQ/openhexa-app/compare/5.14.0...5.15.0) (2026-08-11)


### Features

* format SQL queries from the data studio editor(HEXA-1713) ([#1969](https://github.com/BLSQ/openhexa-app/issues/1969)) ([b6398d9](https://github.com/BLSQ/openhexa-app/commit/b6398d9355da32a763e2548311893e3ffaf0cdcd))


### Bug Fixes

* Cannot return null for non-nullable field WorkspaceInvitationPage.totalItems ([#1995](https://github.com/BLSQ/openhexa-app/issues/1995)) ([043087b](https://github.com/BLSQ/openhexa-app/commit/043087b9dce5be72f3c8a91f18279f3229503053))
* dev auth redirect for webapp local dev workflow ([#1997](https://github.com/BLSQ/openhexa-app/issues/1997)) ([daafd9e](https://github.com/BLSQ/openhexa-app/commit/daafd9ef71db07ab0d70c4f4880326cab8536f08))
* terminating pipeline should be part of the zombie reaper (HEXA-1777) ([#1996](https://github.com/BLSQ/openhexa-app/issues/1996)) ([8bdfeb8](https://github.com/BLSQ/openhexa-app/commit/8bdfeb85244fa2a856d559f5173d9086c957f6bc))

## [5.14.0](https://github.com/BLSQ/openhexa-app/compare/5.13.2...5.14.0) (2026-08-10)


### Features

* add mixpanel autocapture and session replay (HEXA-1679) ([#1931](https://github.com/BLSQ/openhexa-app/issues/1931)) ([a8fa82a](https://github.com/BLSQ/openhexa-app/commit/a8fa82a7d256c95c2e961ccfb5e8a28c013229d8))
* add schema-aware sql autocomplete to Data Studio editor (HEXA-1714) ([#1938](https://github.com/BLSQ/openhexa-app/issues/1938)) ([85630f7](https://github.com/BLSQ/openhexa-app/commit/85630f7d4eac07b2fbed60085aff06094be15bc1))
* agent that generate sql queries(HEXA-1697) ([#1919](https://github.com/BLSQ/openhexa-app/issues/1919)) ([1027bec](https://github.com/BLSQ/openhexa-app/commit/1027bec9bcc741fd601bbf84ac240cd2882e1b5e))
* magical web app local dev (HEXA-1727) ([#1908](https://github.com/BLSQ/openhexa-app/issues/1908)) ([49f87c7](https://github.com/BLSQ/openhexa-app/commit/49f87c7b7910fddf93c6ec23b81125eba7fe1ae8))
* save query shortcut ctrl+s (HEXA-1749) ([#1976](https://github.com/BLSQ/openhexa-app/issues/1976)) ([6da841d](https://github.com/BLSQ/openhexa-app/commit/6da841dd90431a0d46ba0a6256c7d272b5027bae))
* Saved query navigation guard (HEXA-1749) ([#1972](https://github.com/BLSQ/openhexa-app/issues/1972)) ([84e81df](https://github.com/BLSQ/openhexa-app/commit/84e81df97b2caa4b4eec2142d2fba2f921a3883e))
* Saved query table sorting (HEXA-1749) ([#1970](https://github.com/BLSQ/openhexa-app/issues/1970)) ([f494fd3](https://github.com/BLSQ/openhexa-app/commit/f494fd31a567db250d26cc23a841c92d686fbcc5))
* Support the copying of template pipelines to a remote server ([#1935](https://github.com/BLSQ/openhexa-app/issues/1935)) ([1bc9915](https://github.com/BLSQ/openhexa-app/commit/1bc9915e1d4207a190d84751d30299cb02eae177))


### Bug Fixes

* archiving a workspace should rotate db user passwords (HEXA-1773) ([#1988](https://github.com/BLSQ/openhexa-app/issues/1988)) ([8a59ca6](https://github.com/BLSQ/openhexa-app/commit/8a59ca66c2d0d235bd5fbc16a2d28b1916433637))
* archiving workspaces should prevent scheduled pipelines to run (HEXA-1772) ([#1987](https://github.com/BLSQ/openhexa-app/issues/1987)) ([8a8b43b](https://github.com/BLSQ/openhexa-app/commit/8a8b43b479f0fabe634dcf620417ec3d8b93016c))
* documentation for testing webapps locally ([67f95bd](https://github.com/BLSQ/openhexa-app/commit/67f95bde3f59c8dcf653be52a23cb0e161819f29))
* empty non-recognized whitespaces breaking data studio (HEXA-1749)  ([#1978](https://github.com/BLSQ/openhexa-app/issues/1978)) ([6e180c0](https://github.com/BLSQ/openhexa-app/commit/6e180c06fa66e1f94ba9a2241f9cf6c7404e09c5))
* generate token should work for org admin/superusers (HEXA-1747) ([#1915](https://github.com/BLSQ/openhexa-app/issues/1915)) ([3da7b3c](https://github.com/BLSQ/openhexa-app/commit/3da7b3c37a5c4132de452e0d30c57516a3ddfbd2))
* organization UUID not existing ([#1991](https://github.com/BLSQ/openhexa-app/issues/1991)) ([382ba0f](https://github.com/BLSQ/openhexa-app/commit/382ba0fdfc899fdb20adfc88416ff7fc3cba9f9a))
* saved query dialog flickering (HEXA-1762) ([#1968](https://github.com/BLSQ/openhexa-app/issues/1968)) ([6e8c304](https://github.com/BLSQ/openhexa-app/commit/6e8c3044987ba974ebdb7c7802c6cf7eed8c1a72))
* Timestamp formatting and small Django SQL dashboard improvements ([#1971](https://github.com/BLSQ/openhexa-app/issues/1971)) ([c7aeb6c](https://github.com/BLSQ/openhexa-app/commit/c7aeb6cd7facc982adc1f155bc7058884d278548))
* workspaces should always be created inside an organization (HEXA-1729) ([#1914](https://github.com/BLSQ/openhexa-app/issues/1914)) ([54dd495](https://github.com/BLSQ/openhexa-app/commit/54dd495bfad83ca43400053e702cd6366f4738a1))

## [5.13.2](https://github.com/BLSQ/openhexa-app/compare/5.13.1...5.13.2) (2026-07-28)


### Bug Fixes

* reactComponentAnnotation passes props to Fragment ([#1965](https://github.com/BLSQ/openhexa-app/issues/1965)) ([2cb8ca8](https://github.com/BLSQ/openhexa-app/commit/2cb8ca8365460eea8a74730fc991a0f152173420))

## [5.13.1](https://github.com/BLSQ/openhexa-app/compare/5.13.0...5.13.1) (2026-07-28)


### Bug Fixes

* Split QueryLog migration into separate file ([#1963](https://github.com/BLSQ/openhexa-app/issues/1963)) ([f1ddd10](https://github.com/BLSQ/openhexa-app/commit/f1ddd10c4ed999885efe12b0447b1ef8b69bbf76))

## [5.13.0](https://github.com/BLSQ/openhexa-app/compare/5.12.0...5.13.0) (2026-07-27)


### Features

* add DatabaseQueryLog model for auditing SQL queries (HEXA-1668) ([#1900](https://github.com/BLSQ/openhexa-app/issues/1900)) ([62429fd](https://github.com/BLSQ/openhexa-app/commit/62429fd813dc5c53c8d360ffa050834cd3d828f5))
* Add Django admin SQL dashboards (HEXA-1738) ([#1905](https://github.com/BLSQ/openhexa-app/issues/1905)) ([e9005e5](https://github.com/BLSQ/openhexa-app/commit/e9005e577d4ea8c940e7bbfc26d97da9633a3852))
* added banner on sso error (HEXA-1606) ([#1910](https://github.com/BLSQ/openhexa-app/issues/1910)) ([b1142f1](https://github.com/BLSQ/openhexa-app/commit/b1142f161f6f756225b13fcbd9e63e2f4abce4b4))
* data studio saved queries frontend (HEXA-1710) ([#1911](https://github.com/BLSQ/openhexa-app/issues/1911)) ([f281647](https://github.com/BLSQ/openhexa-app/commit/f28164723bdcc77954535bdfae23d93206e02327))


### Bug Fixes

* "Powered by OpenHEXA" banner should not overlap webapp page (HEXA-1751) ([667d301](https://github.com/BLSQ/openhexa-app/commit/667d30136ebb42cd06f2fc821418994dd52b6364))
* read only db user has no select grant on tutorial covid data table (HEXA-1734) ([#1916](https://github.com/BLSQ/openhexa-app/issues/1916)) ([51fb0de](https://github.com/BLSQ/openhexa-app/commit/51fb0dea05c89e23653d28262c996adf2ac82d41))

## [5.12.0](https://github.com/BLSQ/openhexa-app/compare/5.11.1...5.12.0) (2026-07-13)


### Features

* Data Studio frontend - 1st iteration (HEXA-1669) ([#1889](https://github.com/BLSQ/openhexa-app/issues/1889)) ([8a9ae56](https://github.com/BLSQ/openhexa-app/commit/8a9ae565e6e1609180e01747e2f6171251e40d3e))
* data studio saved queries backend (HEXA-1709) ([#1906](https://github.com/BLSQ/openhexa-app/issues/1906)) ([ae290d4](https://github.com/BLSQ/openhexa-app/commit/ae290d4f2ff6ccda7c14edfd6f01c18a54bdad2e))
* s3 storage bucket configuration ([#1899](https://github.com/BLSQ/openhexa-app/issues/1899)) ([46fd7df](https://github.com/BLSQ/openhexa-app/commit/46fd7df79fd832c6215553bcd91f1e78249732c9))


### Bug Fixes

* get static webapp file int cannot represent non integer value (HEXA-1739) ([#1909](https://github.com/BLSQ/openhexa-app/issues/1909)) ([77420a7](https://github.com/BLSQ/openhexa-app/commit/77420a7e963248baa7212b622c467bc59ad9b57e))
* If console doesn't provide AI budget, default to OH trial value ([#1904](https://github.com/BLSQ/openhexa-app/issues/1904)) ([85768d2](https://github.com/BLSQ/openhexa-app/commit/85768d2cf38829e94512a36c1e53c38316e5dbb6))
* workspace viewer permissions frontend issues (HEXA-1732) ([#1898](https://github.com/BLSQ/openhexa-app/issues/1898)) ([a27072c](https://github.com/BLSQ/openhexa-app/commit/a27072c3c3619a5ddf9ec0aebb991d942c12916a))

## [5.11.1](https://github.com/BLSQ/openhexa-app/compare/5.11.0...5.11.1) (2026-07-07)


### Bug Fixes

* git proxy user should auto provision (HEXA-1736) ([#1901](https://github.com/BLSQ/openhexa-app/issues/1901)) ([17c4546](https://github.com/BLSQ/openhexa-app/commit/17c45469d46ac9ede97f2ff92960d093b1f9bc85))

## [5.11.0](https://github.com/BLSQ/openhexa-app/compare/5.10.1...5.11.0) (2026-07-06)


### Features

* `edit_static_webapp_file` MCP tool (HEXA-1703) ([#1878](https://github.com/BLSQ/openhexa-app/issues/1878)) ([a6a9064](https://github.com/BLSQ/openhexa-app/commit/a6a90648b39853791b321a0dbe619c8ed35bb44d))
* Add a script + admin page to duplicate a workspace (v1) (HEXA-1663) ([#1882](https://github.com/BLSQ/openhexa-app/issues/1882)) ([447cb7a](https://github.com/BLSQ/openhexa-app/commit/447cb7aa44686c0526f2cddc49cc39a2ae133d59))
* agent tools automagic (HEXA-1682) ([#1885](https://github.com/BLSQ/openhexa-app/issues/1885)) ([16f1c2e](https://github.com/BLSQ/openhexa-app/commit/16f1c2e45e4283de1820098b2bad56c2646ae1a7))
* agent tools details (HEXA-1682) ([#1872](https://github.com/BLSQ/openhexa-app/issues/1872)) ([fe5d6a8](https://github.com/BLSQ/openhexa-app/commit/fe5d6a8a020d1804115866b9cf2f1617660d6de4))
* api endpoint to allow executing a sql query against the workspace database (HEXA-1665) ([#1873](https://github.com/BLSQ/openhexa-app/issues/1873)) ([c7f5557](https://github.com/BLSQ/openhexa-app/commit/c7f555762b3ec6fdbc82e4dbfdd4814bfa39dcb4))
* Bring AI settings to the organization level (HEXA-1721) ([#1888](https://github.com/BLSQ/openhexa-app/issues/1888)) ([d8986c5](https://github.com/BLSQ/openhexa-app/commit/d8986c5ceb1d67ae916ea7fc4a3a28043dc3e60c))
* Conditional parameters (HEXA-1687) ([#1860](https://github.com/BLSQ/openhexa-app/issues/1860)) ([a64a1ea](https://github.com/BLSQ/openhexa-app/commit/a64a1ea64d5cc451c9b7e6bd0e116175ccbd99d7))
* editing web apps with assistant(HEXA-1699) ([#1874](https://github.com/BLSQ/openhexa-app/issues/1874)) ([ce81f9f](https://github.com/BLSQ/openhexa-app/commit/ce81f9f503939b3228c1663f6a9316f3e810f679))
* expose web app's underlying git server to pull push directly (HEXA-1542) ([#1892](https://github.com/BLSQ/openhexa-app/issues/1892)) ([4940466](https://github.com/BLSQ/openhexa-app/commit/49404662f7cb539ed60e88a7bc4a6cacf46f733a))
* implement WebappUser class for querying GraphQL (HEXA-1619) ([#1836](https://github.com/BLSQ/openhexa-app/issues/1836)) ([a565c0e](https://github.com/BLSQ/openhexa-app/commit/a565c0e54e97134978f97d54673753c4ec2703f4))
* mcp tools get dbschema and dbtable schema ([#1893](https://github.com/BLSQ/openhexa-app/issues/1893)) ([36d22b3](https://github.com/BLSQ/openhexa-app/commit/36d22b3d95578bff4b24f29698b801f00db73882))


### Bug Fixes

* iframe webapp source url change (HEXA-1723) ([#1896](https://github.com/BLSQ/openhexa-app/issues/1896)) ([242286f](https://github.com/BLSQ/openhexa-app/commit/242286f1a713799f28e9dba0aec6e55272a2873a))
* improve `udpate_static_webapp` MCP tool docstring and allow deleting files (HEXA-1703) ([#1877](https://github.com/BLSQ/openhexa-app/issues/1877)) ([53c06ea](https://github.com/BLSQ/openhexa-app/commit/53c06eae0879b805fe4c68246630a06db62e068e))
* mcp should not read binary webapps files (HEXA-1707) ([#1897](https://github.com/BLSQ/openhexa-app/issues/1897)) ([f746fd9](https://github.com/BLSQ/openhexa-app/commit/f746fd932219aa68e14318c0a4b98e8fb116a92c))
* Pipeline AI new proposal was not pending ([#1890](https://github.com/BLSQ/openhexa-app/issues/1890)) ([3bbbe11](https://github.com/BLSQ/openhexa-app/commit/3bbbe11a2a072e4f2263eef25968df79c1449d9f))
* scrollable organization sidebar (HEXA-1706) ([#1883](https://github.com/BLSQ/openhexa-app/issues/1883)) ([012d20d](https://github.com/BLSQ/openhexa-app/commit/012d20dc52c0835318476a172d37b3663db33e96))
* sentry issue smtp authentication failed (HEXA-1673) ([#1871](https://github.com/BLSQ/openhexa-app/issues/1871)) ([120f169](https://github.com/BLSQ/openhexa-app/commit/120f169d4f86d4341e9ede238d26d0c4b82a2af9))
* sub tab for web app api access permissions (HEXA-1722) ([#1887](https://github.com/BLSQ/openhexa-app/issues/1887)) ([4ff8f58](https://github.com/BLSQ/openhexa-app/commit/4ff8f58326501f08ca6930a75f2d752d6e75c2f2))

## [5.10.1](https://github.com/BLSQ/openhexa-app/compare/5.10.0...5.10.1) (2026-06-16)


### Bug Fixes

* fallback to "main" ref when none is provided in `get_static_webapp` MCP query (HEXA-1701) ([#1863](https://github.com/BLSQ/openhexa-app/issues/1863)) ([60463d5](https://github.com/BLSQ/openhexa-app/commit/60463d506f49c75ff9656dc02b540fee190df320))

## [5.10.0](https://github.com/BLSQ/openhexa-app/compare/5.9.0...5.10.0) (2026-06-15)


### Features

* Visualise agent tools ([#1838](https://github.com/BLSQ/openhexa-app/issues/1838)) ([ac09e79](https://github.com/BLSQ/openhexa-app/commit/ac09e79fbabafc1e193c76df5a5caa60e4f0cf10))


### Bug Fixes

* allow re-publishing pipeline after deletion ([#1862](https://github.com/BLSQ/openhexa-app/issues/1862)) ([e347f05](https://github.com/BLSQ/openhexa-app/commit/e347f0532476dfff619a30b2b34845cbdedcaa54))
* remove autos-scroll down when assistant is responding ([#1856](https://github.com/BLSQ/openhexa-app/issues/1856)) ([85a7ce2](https://github.com/BLSQ/openhexa-app/commit/85a7ce2179e9577e16d85d0b5b3455de67f2caa6))
* Small Django admin improvements ([#1853](https://github.com/BLSQ/openhexa-app/issues/1853)) ([2da0e55](https://github.com/BLSQ/openhexa-app/commit/2da0e55e33b4f7833b266acae239a19f8575aeef))

## [5.9.0](https://github.com/BLSQ/openhexa-app/compare/5.8.0...5.9.0) (2026-06-11)


### Features

* Add WHO CIAM login (HEXA-1606) ([#1842](https://github.com/BLSQ/openhexa-app/issues/1842)) ([e47403d](https://github.com/BLSQ/openhexa-app/commit/e47403d0b2c30bfc6db3603ebf5686ccc841c1c9))

## [5.8.0](https://github.com/BLSQ/openhexa-app/compare/5.7.0...5.8.0) (2026-06-10)


### Features

* add update workspace mcp tool ([#1854](https://github.com/BLSQ/openhexa-app/issues/1854)) ([223b3c1](https://github.com/BLSQ/openhexa-app/commit/223b3c1cbaf43d48769fdbc47d323dcafc3d09ee))
* ai can make mistakes disclaimer (HEXA-1675) ([#1843](https://github.com/BLSQ/openhexa-app/issues/1843)) ([3ff78f5](https://github.com/BLSQ/openhexa-app/commit/3ff78f573bcda93bf457aff6268f5a13650cf022))
* improve markdown code styles ([#1821](https://github.com/BLSQ/openhexa-app/issues/1821)) ([9639ec4](https://github.com/BLSQ/openhexa-app/commit/9639ec499d36791e96e31c18f84d6779df964e9a))
* MCP tool to get webapp by slug (HEXA-1688) ([#1846](https://github.com/BLSQ/openhexa-app/issues/1846)) ([8a90a06](https://github.com/BLSQ/openhexa-app/commit/8a90a064c7183395071872791a28d0ec9eb0b533))
* sort pipelines by creation date ([#1822](https://github.com/BLSQ/openhexa-app/issues/1822)) ([a42ccaa](https://github.com/BLSQ/openhexa-app/commit/a42ccaa8d9aa8167b8f0d8f5e50cfad1fdcf57a3))
* webb app diffs and browse at this point button ([#1804](https://github.com/BLSQ/openhexa-app/issues/1804)) ([8e5757f](https://github.com/BLSQ/openhexa-app/commit/8e5757fcade7112a6443e61f3b8637f586f6c35b))


### Bug Fixes

* add GraphQL documentation for static webapps + remove delete operations from webapp scope (HEXA-1653) ([#1825](https://github.com/BLSQ/openhexa-app/issues/1825)) ([462d895](https://github.com/BLSQ/openhexa-app/commit/462d89543eb0ef661e374b0c17acf3b5e9f3d6dc))
* allow to create a complete version from a pipeline creation (HEXA-1661) ([#1819](https://github.com/BLSQ/openhexa-app/issues/1819)) ([f86f732](https://github.com/BLSQ/openhexa-app/commit/f86f732ecd3fbc81bf8be8bb6b08c2f27af01e35))
* Clarify the cron schedule to avoid user confusing ([#1840](https://github.com/BLSQ/openhexa-app/issues/1840)) ([cc8bf97](https://github.com/BLSQ/openhexa-app/commit/cc8bf97dbada87f975ab8f05261eda1c7e6f062f))
* docker pipeline runner is restarting all running pipelines on restart (HEXA-1660) ([#1818](https://github.com/BLSQ/openhexa-app/issues/1818)) ([f634020](https://github.com/BLSQ/openhexa-app/commit/f63402006f6f738539ce3fa665f5a1cac09c539c))
* error on hitting maximum tokens is not well handled on ai agent (Hexa-1635)  ([#1841](https://github.com/BLSQ/openhexa-app/issues/1841)) ([0f5ff16](https://github.com/BLSQ/openhexa-app/commit/0f5ff1611eedf6c58a489112f202ae4eb7c81a95))
* Improve agents change proposals (HEXA-1646) ([#1814](https://github.com/BLSQ/openhexa-app/issues/1814)) ([aa505a4](https://github.com/BLSQ/openhexa-app/commit/aa505a44b49da7c77efb8a1122823eea892984d4))
* increase request size limit (HEXA-1662) ([#1820](https://github.com/BLSQ/openhexa-app/issues/1820)) ([64cc88e](https://github.com/BLSQ/openhexa-app/commit/64cc88e8262830689119712c67a49f3233098a21))
* Long Runs parameters not breaking layout (HEXA-1656) ([#1831](https://github.com/BLSQ/openhexa-app/issues/1831)) ([92e1d21](https://github.com/BLSQ/openhexa-app/commit/92e1d21665741449b6a743b3e036e0a76646ddc8))
* MCP create pipeline version only takes a single file (HEXA-1648) ([#1848](https://github.com/BLSQ/openhexa-app/issues/1848)) ([950ba24](https://github.com/BLSQ/openhexa-app/commit/950ba247d49f1091d6a173958b27699052201549))
* prevent scroll glitch in response streaming in chatpanel ([#1811](https://github.com/BLSQ/openhexa-app/issues/1811)) ([b086220](https://github.com/BLSQ/openhexa-app/commit/b08622035f11c67b28d1adeecc5385c175e536a6))
* route Mixpanel events directly to EU endpoint ([#1837](https://github.com/BLSQ/openhexa-app/issues/1837)) ([e77e325](https://github.com/BLSQ/openhexa-app/commit/e77e3251d585146e1b23b617555a60d66cefd235))
* sentry issue no sample found for file xxx (HEXA-1672) ([#1839](https://github.com/BLSQ/openhexa-app/issues/1839)) ([30119a3](https://github.com/BLSQ/openhexa-app/commit/30119a31a7bb7590e649abf9887271bfdcdb668d))
* silence webapp GraphQL errors to warning in Sentry ([#1847](https://github.com/BLSQ/openhexa-app/issues/1847)) ([6d3a88d](https://github.com/BLSQ/openhexa-app/commit/6d3a88da9105eb48943961dbcc009a83b903109e))
* stringify object values in file sample for rendering ([#1849](https://github.com/BLSQ/openhexa-app/issues/1849)) ([1e149b5](https://github.com/BLSQ/openhexa-app/commit/1e149b53d876e83f6d056f25540c8b8f866bee5a))
* unknown format in dynamic choices param (HEXA-1620) ([#1830](https://github.com/BLSQ/openhexa-app/issues/1830)) ([eda62e2](https://github.com/BLSQ/openhexa-app/commit/eda62e2f959964b4bc0f4aba19857d9eb7e101c3))
* user manual links ([2a87963](https://github.com/BLSQ/openhexa-app/commit/2a87963b71a595ef72700486e0389071c0abedb0))

## [5.7.0](https://github.com/BLSQ/openhexa-app/compare/5.6.2...5.7.0) (2026-05-26)


### Features

* disallow empty pipelines ([#1813](https://github.com/BLSQ/openhexa-app/issues/1813)) ([907bbd8](https://github.com/BLSQ/openhexa-app/commit/907bbd8637e9b95244a70ea5660b851bb666620f))
* expose read only data exploration tools to agent (HEXA-1653) ([#1823](https://github.com/BLSQ/openhexa-app/issues/1823)) ([4e6f58c](https://github.com/BLSQ/openhexa-app/commit/4e6f58c8f5469f3ab101200beae045311f021f09))
* pipeline conversation history on code screen(HEXA-1624) ([#1784](https://github.com/BLSQ/openhexa-app/issues/1784)) ([8518cf1](https://github.com/BLSQ/openhexa-app/commit/8518cf13c99c9cf2c276f32f9a11480ca7d3da9d))
* pipeline run parameters - dynamic choices (HEXA-1620) ([#1780](https://github.com/BLSQ/openhexa-app/issues/1780)) ([91b3912](https://github.com/BLSQ/openhexa-app/commit/91b39126fd671240a390491a5591bde618033c04))
* Pipelines template version name & documentation (HEXA-1546) ([#1807](https://github.com/BLSQ/openhexa-app/issues/1807)) ([79b6e79](https://github.com/BLSQ/openhexa-app/commit/79b6e79df551d1acf0dd1578ed975aa1b5f5fcb6))
* tighten system instructions ([#1787](https://github.com/BLSQ/openhexa-app/issues/1787)) ([ecd3619](https://github.com/BLSQ/openhexa-app/commit/ecd361965b76449b01ae0d81b7faf6a87afff283))


### Bug Fixes

* Correctly set web apps domain in ALLOWED_HOSTS + CORS ([#1801](https://github.com/BLSQ/openhexa-app/issues/1801)) ([741e009](https://github.com/BLSQ/openhexa-app/commit/741e009a4d6336cb54a5978414272b4f11b204fe))
* Don't corrupt web apps images upon upload (HEXA-1564) ([#1815](https://github.com/BLSQ/openhexa-app/issues/1815)) ([5c806fe](https://github.com/BLSQ/openhexa-app/commit/5c806fe1af07722ab9018680dc1e068dcdbc9ec2))
* improve get_help_or_doc index of reachable documentation + improve documentation summaries (HEXA-1653) ([#1826](https://github.com/BLSQ/openhexa-app/issues/1826)) ([fd9100c](https://github.com/BLSQ/openhexa-app/commit/fd9100c44cc7cad4bef42b8f2170869422bfcdb5))
* split toolbox documentation (HEXA-1653) ([#1824](https://github.com/BLSQ/openhexa-app/issues/1824)) ([75eac6b](https://github.com/BLSQ/openhexa-app/commit/75eac6b64807a7720ab140af03d187e45e9bf4fd))

## [5.6.2](https://github.com/BLSQ/openhexa-app/compare/5.6.1...5.6.2) (2026-05-13)


### Bug Fixes

* fix incorrect Connection import path in toolbox docs ([cb9e75a](https://github.com/BLSQ/openhexa-app/commit/cb9e75ad2fd252076d5c788ed4a646a7e3792ec3))

## [5.6.1](https://github.com/BLSQ/openhexa-app/compare/5.6.0...5.6.1) (2026-05-12)


### Bug Fixes

* rw roles ([#1802](https://github.com/BLSQ/openhexa-app/issues/1802)) ([d4fd12b](https://github.com/BLSQ/openhexa-app/commit/d4fd12b307eb25f07ee01d19062326d18359ede0))

## [5.6.0](https://github.com/BLSQ/openhexa-app/compare/5.5.0...5.6.0) (2026-05-11)


### Features

* add documentation on how to use the GraphQL API in web apps (HEXA-1642) ([#1789](https://github.com/BLSQ/openhexa-app/issues/1789)) ([e214b6b](https://github.com/BLSQ/openhexa-app/commit/e214b6b7bf51f5340fa0bea77583b6011f7cc1df))


### Bug Fixes

* AI agent streaming URL fallback ([#1797](https://github.com/BLSQ/openhexa-app/issues/1797)) ([6b7da38](https://github.com/BLSQ/openhexa-app/commit/6b7da387895662bc878caf7c344a8c322e225f6e))
* Bring back Django auto reload for local development ([#1790](https://github.com/BLSQ/openhexa-app/issues/1790)) ([1101ceb](https://github.com/BLSQ/openhexa-app/commit/1101ceb3deb8ba0c9e96d3cc561875936a5fe679))

## [5.5.0](https://github.com/BLSQ/openhexa-app/compare/5.4.3...5.5.0) (2026-05-08)


### Features

* SSE in agent loop ([#1750](https://github.com/BLSQ/openhexa-app/issues/1750)) ([38732af](https://github.com/BLSQ/openhexa-app/commit/38732afa12dc3437360d5c13b04c3339b00e947c))


### Bug Fixes

* folder cant be deleted (HEXA-1622) ([#1774](https://github.com/BLSQ/openhexa-app/issues/1774)) ([823efa7](https://github.com/BLSQ/openhexa-app/commit/823efa773456b164b7f9b794449ddc28328d7878))
* iframe webapps should render the source url in an iframe and not through subdomain (HEXA-1639) ([#1782](https://github.com/BLSQ/openhexa-app/issues/1782)) ([9f36eaa](https://github.com/BLSQ/openhexa-app/commit/9f36eaa06b63f0cd0c2ab0c023dff70d2f905361))
* instrument internal ai agent and mcp clients with documentation (HEXA-1631) ([#1788](https://github.com/BLSQ/openhexa-app/issues/1788)) ([3084fb9](https://github.com/BLSQ/openhexa-app/commit/3084fb9e844bdfa574438f1630a57c320186ee52))
* preview url shows outdated content (HEXA-1636) ([#1779](https://github.com/BLSQ/openhexa-app/issues/1779)) ([1db020d](https://github.com/BLSQ/openhexa-app/commit/1db020d5cb50ac79c3e036e46c1eb6dc2c0b5f92))
* Read-only user should not be able to create tables (HEXA-1630) ([#1785](https://github.com/BLSQ/openhexa-app/issues/1785)) ([334cb54](https://github.com/BLSQ/openhexa-app/commit/334cb54aa700e7331e7258a9f5c0d58d5a635e71))
* reloading newly created pipelines from either template or from sdk ([#1776](https://github.com/BLSQ/openhexa-app/issues/1776)) ([ba6a8fb](https://github.com/BLSQ/openhexa-app/commit/ba6a8fbe2f04b25f5e869d1b7e57c22448a15af6))
* show a button to reconnect in case of pipeline logs SSE drop (HEXA-1632) ([#1778](https://github.com/BLSQ/openhexa-app/issues/1778)) ([1349744](https://github.com/BLSQ/openhexa-app/commit/1349744a979a1ee56ea4fb89173b846c408ff81e))

## [5.4.3](https://github.com/BLSQ/openhexa-app/compare/5.4.2...5.4.3) (2026-04-27)


### Bug Fixes

* psycopg2 imports ([#1773](https://github.com/BLSQ/openhexa-app/issues/1773)) ([0bc8598](https://github.com/BLSQ/openhexa-app/commit/0bc85986f0f8ac65e2207f6de0c78341055e8d89))
* webapps preview origin check (HEXA-1629) ([#1771](https://github.com/BLSQ/openhexa-app/issues/1771)) ([437c2db](https://github.com/BLSQ/openhexa-app/commit/437c2db77872515f1a4d0cb2de52b9f4c9e82c71))

## [5.4.2](https://github.com/BLSQ/openhexa-app/compare/5.4.1...5.4.2) (2026-04-27)


### Bug Fixes

* group webapp icon name ([#1767](https://github.com/BLSQ/openhexa-app/issues/1767)) ([3d2da06](https://github.com/BLSQ/openhexa-app/commit/3d2da0636dad23835b30ff79cb8c9751d5988db1))
* mixpanel events for webapps graphql queries([#1765](https://github.com/BLSQ/openhexa-app/issues/1765)) ([72d3ec3](https://github.com/BLSQ/openhexa-app/commit/72d3ec3ae5c58d682f7ef1e0a1d7c1323ac93894))
* preview of private static web apps (HEXA-1604) ([#1764](https://github.com/BLSQ/openhexa-app/issues/1764)) ([c5de87a](https://github.com/BLSQ/openhexa-app/commit/c5de87a5ba7335e6b4cdeeb5fba01ac8f4a05f74))
* Web app subdomain validation + logfire environment setting ([#1763](https://github.com/BLSQ/openhexa-app/issues/1763)) ([ae2e4d6](https://github.com/BLSQ/openhexa-app/commit/ae2e4d694b03f99f4c1b9e189d5952aab8feaa8c))

## [5.4.1](https://github.com/BLSQ/openhexa-app/compare/5.4.0...5.4.1) (2026-04-24)


### Bug Fixes

* auto-update pipeline run status on list page ([#1761](https://github.com/BLSQ/openhexa-app/issues/1761)) ([150fb28](https://github.com/BLSQ/openhexa-app/commit/150fb282ed24d9e0376381840877f256e211efdd))
* Naming agent sometimes fails (HEXA-1603) ([#1759](https://github.com/BLSQ/openhexa-app/issues/1759)) ([bc67d86](https://github.com/BLSQ/openhexa-app/commit/bc67d8648aa81178c7e12b495aba216f99840e75))

## [5.4.0](https://github.com/BLSQ/openhexa-app/compare/5.3.0...5.4.0) (2026-04-23)


### Features

* allow users to host webapp on custom domain (Hexa 1428 ) ([2a1d227](https://github.com/BLSQ/openhexa-app/commit/2a1d22721c0f6eff895617db9996f619edb7a653))
* authorize webapps to access assets in the workspace (HEXA-1582) ([#1753](https://github.com/BLSQ/openhexa-app/issues/1753)) ([83153a5](https://github.com/BLSQ/openhexa-app/commit/83153a5b88d405f7c4989c5254054c6b55f28b38))
* select a specific version for scheduled pipelines runs(Hexa 1589) ([#1741](https://github.com/BLSQ/openhexa-app/issues/1741)) ([58d2311](https://github.com/BLSQ/openhexa-app/commit/58d231178ea2f619399ccac2b9f218c9f7a6daf8))


### Bug Fixes

* **deps:** update dependency uuid to v14 [security] ([#1756](https://github.com/BLSQ/openhexa-app/issues/1756)) ([b0e4abb](https://github.com/BLSQ/openhexa-app/commit/b0e4abb67a0a2bcb3fa77a248993f04e7edf4b4c))
* ensure SSE pipeline messages point to API URL ([#1757](https://github.com/BLSQ/openhexa-app/issues/1757)) ([a1ec8bc](https://github.com/BLSQ/openhexa-app/commit/a1ec8bc78406c7a2473d339de2d2a5b6fffa9908))
* hide MCP connection field values (HEXA-1612)([#1758](https://github.com/BLSQ/openhexa-app/issues/1758)) ([03f70ae](https://github.com/BLSQ/openhexa-app/commit/03f70aea56f5ab1485b44dd257d1c3b161b8959f))
* OH logo is stretched in the email ([#1752](https://github.com/BLSQ/openhexa-app/issues/1752)) ([d1b150e](https://github.com/BLSQ/openhexa-app/commit/d1b150e121bc4db1b9e108cd6937aa80dd840246))

## [5.3.0](https://github.com/BLSQ/openhexa-app/compare/5.2.0...5.3.0) (2026-04-21)


### Features

* AI Assistant - edit pipelines (HEXA-1515) ([#1723](https://github.com/BLSQ/openhexa-app/issues/1723)) ([52d34b4](https://github.com/BLSQ/openhexa-app/commit/52d34b44055d380c93857e11848cd0fbea1fbf8d))
* S3 file storage backend (HEXA-1585) ([#1731](https://github.com/BLSQ/openhexa-app/issues/1731)) ([c88c48e](https://github.com/BLSQ/openhexa-app/commit/c88c48e1e9ffb62ac12e04153be54030c9fd8b21))

## [5.2.0](https://github.com/BLSQ/openhexa-app/compare/5.1.3...5.2.0) (2026-04-16)


### Features

* show run parameters on pipeline runs list page (HEXA-1586) ([#1732](https://github.com/BLSQ/openhexa-app/issues/1732)) ([40ed1fe](https://github.com/BLSQ/openhexa-app/commit/40ed1fe3b4cb62d1dbddcc0a4bc513b71c32cd8e))


### Bug Fixes

* sentry issue (HEXA-1590) ([#1748](https://github.com/BLSQ/openhexa-app/issues/1748)) ([862bd9c](https://github.com/BLSQ/openhexa-app/commit/862bd9c816634726a1cea3e2b9592d00ab96c1ac))

## [5.1.3](https://github.com/BLSQ/openhexa-app/compare/5.1.2...5.1.3) (2026-04-16)


### Bug Fixes

* circular imports (HEXA-1590)([#1745](https://github.com/BLSQ/openhexa-app/issues/1745)) ([5d6b01d](https://github.com/BLSQ/openhexa-app/commit/5d6b01d0286fc7fe440ee3f507f247af06ef009b))

## [5.1.2](https://github.com/BLSQ/openhexa-app/compare/5.1.1...5.1.2) (2026-04-16)


### Bug Fixes

* disable lifespan for Uvicorn (HEXA-1590) ([#1743](https://github.com/BLSQ/openhexa-app/issues/1743)) ([ad05e83](https://github.com/BLSQ/openhexa-app/commit/ad05e833504fd2c062737fcdc14ccbc05e4b76a3))
* ignore auth error for Sentry (HEXA-1590)([#1742](https://github.com/BLSQ/openhexa-app/issues/1742)) ([61edb65](https://github.com/BLSQ/openhexa-app/commit/61edb65e2491d7a40e7862a8b7edd4ef5e8baf8c))

## [5.1.1](https://github.com/BLSQ/openhexa-app/compare/5.1.0...5.1.1) (2026-04-15)


### Bug Fixes

* admin page for web apps ([#1738](https://github.com/BLSQ/openhexa-app/issues/1738)) ([fa210bc](https://github.com/BLSQ/openhexa-app/commit/fa210bc01c2da8eed05ec0da8aa26cb3c474cab5))
* OH banner should appear for static web apps and other webapps on subdomains (HEXA-1588) ([#1739](https://github.com/BLSQ/openhexa-app/issues/1739)) ([f67092b](https://github.com/BLSQ/openhexa-app/commit/f67092b9bdcb2de2b19ca156e318a6c0a54d2e28))
* simplify session cookie handling in middleware ([#1737](https://github.com/BLSQ/openhexa-app/issues/1737)) ([9fd32e0](https://github.com/BLSQ/openhexa-app/commit/9fd32e0e778a0520b3729f4e71b701847d828d63))

## [5.1.0](https://github.com/BLSQ/openhexa-app/compare/5.0.1...5.1.0) (2026-04-10)


### Features

* add secret parameter type for pipeline parameters ([#1719](https://github.com/BLSQ/openhexa-app/issues/1719)) ([eb24f2f](https://github.com/BLSQ/openhexa-app/commit/eb24f2f4952ee87c620c209124c36125f1be9ccc))
* Agent AI - create pipeline (HEXA-1514) ([#1693](https://github.com/BLSQ/openhexa-app/issues/1693)) ([2db3133](https://github.com/BLSQ/openhexa-app/commit/2db313358f9137f6ab2f92d712bc6c9b1094769f))
* allow disabling the powered by banner for public web apps (HEXA-1555) ([#1698](https://github.com/BLSQ/openhexa-app/issues/1698)) ([7d0554d](https://github.com/BLSQ/openhexa-app/commit/7d0554d7192591a2bf3f105b7907de0fcc7dd8d3))
* Faster Frontend -&gt; Next data json improvement ([#1679](https://github.com/BLSQ/openhexa-app/issues/1679)) ([087fc1e](https://github.com/BLSQ/openhexa-app/commit/087fc1e02232f6b2e167653f09acd74edb6bd55a))
* implement sse pipeline run detail page (Hexa 1545) ([#1665](https://github.com/BLSQ/openhexa-app/issues/1665)) ([e6db80a](https://github.com/BLSQ/openhexa-app/commit/e6db80a0c8a301bdc6bb9fca87dd82c098ede89c))
* MCP extensive tool set (HEXA-1565) ([#1718](https://github.com/BLSQ/openhexa-app/issues/1718)) ([03007d6](https://github.com/BLSQ/openhexa-app/commit/03007d672215ac2db02da74c504423b94389a359))
* Serve static webapps from their own subdomain (HEXA-1569) ([#1722](https://github.com/BLSQ/openhexa-app/issues/1722)) ([90aaadf](https://github.com/BLSQ/openhexa-app/commit/90aaadf50b1045a8a2de8dbf00b642021d6f04bd))
* view AI api key usage (HEXA-1516, HEXA-1517) ([#1668](https://github.com/BLSQ/openhexa-app/issues/1668)) ([bd52f37](https://github.com/BLSQ/openhexa-app/commit/bd52f372c6501406716751639e3d989a9f8d4830))
* visualising history and commits ([#1690](https://github.com/BLSQ/openhexa-app/issues/1690)) ([833a1be](https://github.com/BLSQ/openhexa-app/commit/833a1be9aefc4a6721cb1e31f5057787070282fa))


### Bug Fixes

* Don't silently drop GCP bucket folders (HEXA-1547) ([#1699](https://github.com/BLSQ/openhexa-app/issues/1699)) ([5c07379](https://github.com/BLSQ/openhexa-app/commit/5c0737948c0c16f3bbed5761112c14a9e2993b33))
* editing files should load new one (HEXA-1584) ([#1724](https://github.com/BLSQ/openhexa-app/issues/1724)) ([720b637](https://github.com/BLSQ/openhexa-app/commit/720b637ed5f6da74b66785ee11ff02ea0acff1a6))
* make static web app actions more resilient (HEXA-1567) ([#1709](https://github.com/BLSQ/openhexa-app/issues/1709)) ([6816e30](https://github.com/BLSQ/openhexa-app/commit/6816e30b0d64ce2862b9746f748ec12b6af9de59))
* mcp auth success page should follow our style (HEXA-1551) ([#1708](https://github.com/BLSQ/openhexa-app/issues/1708)) ([f4d69fc](https://github.com/BLSQ/openhexa-app/commit/f4d69fc15398db139011d4811a1089133a74052b))
* play page layout (HEXA-1570) ([#1705](https://github.com/BLSQ/openhexa-app/issues/1705)) ([0a9ee6b](https://github.com/BLSQ/openhexa-app/commit/0a9ee6b463230988e0639e74c54a6b0da88fe67c))
* static webapps shouldn't have allow same origin (HEXA-1563) ([#1701](https://github.com/BLSQ/openhexa-app/issues/1701)) ([43e1494](https://github.com/BLSQ/openhexa-app/commit/43e1494fd9683a15faa65cd621f12a9494260a8d))
* UI on editing whole codemirror file (HEXA-1568) ([#1703](https://github.com/BLSQ/openhexa-app/issues/1703)) ([f219969](https://github.com/BLSQ/openhexa-app/commit/f2199696543954d3f074b39fe1f678cc03388923))
* UI on saving web app file (HEXA-1566) ([#1702](https://github.com/BLSQ/openhexa-app/issues/1702)) ([e2908a0](https://github.com/BLSQ/openhexa-app/commit/e2908a0685c98f370e0e3724c1ba5b90ebf85fe0))
* unathenticated error redirect bug ([#1700](https://github.com/BLSQ/openhexa-app/issues/1700)) ([0f627e7](https://github.com/BLSQ/openhexa-app/commit/0f627e76c339a21d38c71d11b08ee3c806be1a56))

## [5.0.1](https://github.com/BLSQ/openhexa-app/compare/5.0.0...5.0.1) (2026-03-19)


### Bug Fixes

* git server authentication ([#1691](https://github.com/BLSQ/openhexa-app/issues/1691)) ([ab62f4f](https://github.com/BLSQ/openhexa-app/commit/ab62f4f0c828f48cf667d3195f2366daa75e3e22))

## [5.0.0](https://github.com/BLSQ/openhexa-app/compare/4.6.1...5.0.0) (2026-03-19)


### ⚠ BREAKING CHANGES

* git server integration for Static Webapps (HEXA-1538) ([#1666](https://github.com/BLSQ/openhexa-app/issues/1666))

### Features

* git server integration for Static Webapps (HEXA-1538) ([#1666](https://github.com/BLSQ/openhexa-app/issues/1666)) ([71ba72d](https://github.com/BLSQ/openhexa-app/commit/71ba72d03b8b8b7338524bdbd7c0fca525aa89ad))

## [4.6.1](https://github.com/BLSQ/openhexa-app/compare/4.6.0...4.6.1) (2026-03-18)


### Bug Fixes

* MCP redirection + small addition to wiki ([#1686](https://github.com/BLSQ/openhexa-app/issues/1686)) ([386dbab](https://github.com/BLSQ/openhexa-app/commit/386dbab5bba7d5f192da150aec0d819d409e43d7))

## [4.6.0](https://github.com/BLSQ/openhexa-app/compare/4.5.1...4.6.0) (2026-03-18)


### Features

* OH Agent: Implement the main agent loop and DB models (HEXA-1512) ([#1654](https://github.com/BLSQ/openhexa-app/issues/1654)) ([4803b94](https://github.com/BLSQ/openhexa-app/commit/4803b944d3d18a00f17cc7518817f109dcdf600b))
* wiki documentation about the new MCP server (HEXA-1553) ([#1672](https://github.com/BLSQ/openhexa-app/issues/1672)) ([23517d8](https://github.com/BLSQ/openhexa-app/commit/23517d80533acf66caa7c414b02fc29149d0b577))


### Bug Fixes

* Allow fixture creation with --no-input for localhosting ([#1681](https://github.com/BLSQ/openhexa-app/issues/1681)) ([aed8b9e](https://github.com/BLSQ/openhexa-app/commit/aed8b9e5d75e8e088060488f837fe605e3e2ccf3))
* external servers connection errors returned to sentry ([#1667](https://github.com/BLSQ/openhexa-app/issues/1667)) ([4942365](https://github.com/BLSQ/openhexa-app/commit/494236518ca2dda3642f3887c3fa6853c342466c))
* minor webapps bugs (HEXA-1556, HEXA-1558, HEXA-1559, HEXA-1560) ([#1676](https://github.com/BLSQ/openhexa-app/issues/1676)) ([70c0b53](https://github.com/BLSQ/openhexa-app/commit/70c0b53d52c1bea47db42dcc3c047b0323ccb4a6))
* table row count should be accurate (HEXA-1557) ([#1677](https://github.com/BLSQ/openhexa-app/issues/1677)) ([f3439f7](https://github.com/BLSQ/openhexa-app/commit/f3439f7cbf154d832b6fced0ae158788d90c6d3c))

## [4.5.1](https://github.com/BLSQ/openhexa-app/compare/4.5.0...4.5.1) (2026-03-11)


### Bug Fixes

* MCP with Gemini CLI ([#1669](https://github.com/BLSQ/openhexa-app/issues/1669)) ([d87f371](https://github.com/BLSQ/openhexa-app/commit/d87f3718bdedb1ceaa2856ec050fd7d2283354d9))

## [4.5.0](https://github.com/BLSQ/openhexa-app/compare/4.4.1...4.5.0) (2026-03-06)


### Features

* add concurrent indexes on PipelineRun.state and execution_date (HEXA-1470) ([#1642](https://github.com/BLSQ/openhexa-app/issues/1642)) ([b067a22](https://github.com/BLSQ/openhexa-app/commit/b067a2226e6e4c8d2c4b79344f3d55cf73730fef))
* OpenHexa MCP server (HEXA-1507) ([#1638](https://github.com/BLSQ/openhexa-app/issues/1638)) ([64c5a4d](https://github.com/BLSQ/openhexa-app/commit/64c5a4d253f0f9b65e8d06ee5c41043ea3f20cfc))


### Bug Fixes

* Images and Django admin paths when serving OH from a path (HEXA-1537) ([#1660](https://github.com/BLSQ/openhexa-app/issues/1660)) ([fe995ed](https://github.com/BLSQ/openhexa-app/commit/fe995ed6ffe6d8d19ae2444f49a81defbe5923a4))

## [4.4.1](https://github.com/BLSQ/openhexa-app/compare/4.4.0...4.4.1) (2026-03-03)


### Bug Fixes

* Also take into account backend prefix for static assets ([#1658](https://github.com/BLSQ/openhexa-app/issues/1658)) ([11f3db1](https://github.com/BLSQ/openhexa-app/commit/11f3db14ef654aa9107f0c2ef713052fadcaf335))

## [4.4.0](https://github.com/BLSQ/openhexa-app/compare/4.3.0...4.4.0) (2026-03-03)


### Features

* add SubscriptionLimitTooltip and disable Workspace button at limit (HEXA-1524) ([#1643](https://github.com/BLSQ/openhexa-app/issues/1643)) ([5e33f62](https://github.com/BLSQ/openhexa-app/commit/5e33f6278cc453412aeed60b5e85e681e6585133))


### Bug Fixes

* stop sending  false to sentry no sample found after file preview of  non tabular files ([#1648](https://github.com/BLSQ/openhexa-app/issues/1648)) ([5c289a3](https://github.com/BLSQ/openhexa-app/commit/5c289a3b971804be507953518afb183beb4b2874))
* Update GH action to allow adding prefix ENV vars... ([#1651](https://github.com/BLSQ/openhexa-app/issues/1651)) ([ef8ce7b](https://github.com/BLSQ/openhexa-app/commit/ef8ce7b59dbb8e792d913dff67f29fb7100776df))

## [4.3.0](https://github.com/BLSQ/openhexa-app/compare/4.2.0...4.3.0) (2026-02-26)


### Features

* allow users to publish webapps to the world (HEXA-1426, HEXA-1427, HEXA-1528) ([#1634](https://github.com/BLSQ/openhexa-app/issues/1634)) ([35531e8](https://github.com/BLSQ/openhexa-app/commit/35531e86cd135fbfcb2afdf2a912de4e50ecb419))


### Bug Fixes

* as a Django admin, I cannot view/edit the pod limits on an organization subscription (HEXA-1525) ([#1641](https://github.com/BLSQ/openhexa-app/issues/1641)) ([40d9fce](https://github.com/BLSQ/openhexa-app/commit/40d9fce7e99fc75e1ebd99e8bdcaaeea5aece114))
* changing error handling to prevent test connection errors to go to sentry ([#1637](https://github.com/BLSQ/openhexa-app/issues/1637)) ([565ea4a](https://github.com/BLSQ/openhexa-app/commit/565ea4ab1dddead9af381c2291cedfd04ec831e6))
* no dropdown for superset instance when there is only one (HEXA-1527) ([#1639](https://github.com/BLSQ/openhexa-app/issues/1639)) ([b2b1e42](https://github.com/BLSQ/openhexa-app/commit/b2b1e42112a6fbe350c462656679c21880b9d62d))

## [4.2.0](https://github.com/BLSQ/openhexa-app/compare/4.1.0...4.2.0) (2026-02-23)


### Features

* combining name and code for better readability of  the pipeline table ([#1635](https://github.com/BLSQ/openhexa-app/issues/1635)) ([5412122](https://github.com/BLSQ/openhexa-app/commit/54121228d6f9d8560a3e737b9979b50ca3211e83))
* improve sorting UX ([#1632](https://github.com/BLSQ/openhexa-app/issues/1632)) ([9984d50](https://github.com/BLSQ/openhexa-app/commit/9984d504fdce563a8a169fa9765458b46fa42ad6))


### Bug Fixes

* webapp list page UI (HEXA-1455) ([#1627](https://github.com/BLSQ/openhexa-app/issues/1627)) ([16983d9](https://github.com/BLSQ/openhexa-app/commit/16983d96ad3cb2387ef10f2cbdd403419f0e34d6))

## [4.1.0](https://github.com/BLSQ/openhexa-app/compare/4.0.0...4.1.0) (2026-02-20)


### Features

* **Storage:** Support Azure Blob storage ([6a8b11d](https://github.com/BLSQ/openhexa-app/commit/6a8b11d2fca1bcabea1119545e52305a2bc8e5a3))
* **Storage:** Support Azure Blob storage (HEXA-1475) ([#1559](https://github.com/BLSQ/openhexa-app/issues/1559)) ([6a8b11d](https://github.com/BLSQ/openhexa-app/commit/6a8b11d2fca1bcabea1119545e52305a2bc8e5a3))
* supporting the preview of json,geojson,yaml,yml and xml (HEXA-1510) ([#1626](https://github.com/BLSQ/openhexa-app/issues/1626)) ([16eb960](https://github.com/BLSQ/openhexa-app/commit/16eb960da27023c46f478c6021878e5e98524cdb))


### Bug Fixes

* **AzureBlobStorage:** Update placeholder blob naming and improve delete logic ([6a8b11d](https://github.com/BLSQ/openhexa-app/commit/6a8b11d2fca1bcabea1119545e52305a2bc8e5a3))
* **DB:** Adaptation for PG16 ([6a8b11d](https://github.com/BLSQ/openhexa-app/commit/6a8b11d2fca1bcabea1119545e52305a2bc8e5a3))
* disable pipeline scheduling ([#1631](https://github.com/BLSQ/openhexa-app/issues/1631)) ([7b9bcda](https://github.com/BLSQ/openhexa-app/commit/7b9bcdae96727c09fa692f48ddc7b725159c1122))
* Fix demo data import ([6a8b11d](https://github.com/BLSQ/openhexa-app/commit/6a8b11d2fca1bcabea1119545e52305a2bc8e5a3))
* HEXA-1157 pipeline decription: show markdown format ([#1628](https://github.com/BLSQ/openhexa-app/issues/1628)) ([cc2c0c9](https://github.com/BLSQ/openhexa-app/commit/cc2c0c9a51000a3acbb3d040a191c44218b208ce))
* HEXA-1323 Dataset total rows ([#1615](https://github.com/BLSQ/openhexa-app/issues/1615)) ([6d34dae](https://github.com/BLSQ/openhexa-app/commit/6d34dae44110448195b3858c9ee96a6ce76237c7))
* Remove the STORAGE_BACKEND='azure' from the docker-compose.yaml file ([6a8b11d](https://github.com/BLSQ/openhexa-app/commit/6a8b11d2fca1bcabea1119545e52305a2bc8e5a3))
* Update Azurite configuration for testing and adjust connection settings in AzureBlobStorage tests ([6a8b11d](https://github.com/BLSQ/openhexa-app/commit/6a8b11d2fca1bcabea1119545e52305a2bc8e5a3))

## [4.0.0](https://github.com/BLSQ/openhexa-app/compare/3.1.1...4.0.0) (2026-02-18)


### ⚠ BREAKING CHANGES

* allow creating public superset dashboard from webapps (HEXA-1443) ([#1620](https://github.com/BLSQ/openhexa-app/issues/1620))

### Features

* allow creating public superset dashboard from webapps (HEXA-1443) ([#1620](https://github.com/BLSQ/openhexa-app/issues/1620)) ([fa77296](https://github.com/BLSQ/openhexa-app/commit/fa77296a591c1882934f11b7bbd6d1fa1092e9f8))
* limitations on pipeline run for free trial (CONSOLE-62, CONSOLE-63) ([#1616](https://github.com/BLSQ/openhexa-app/issues/1616)) ([fd4bdb0](https://github.com/BLSQ/openhexa-app/commit/fd4bdb0e700e93c4c00c07fb214758cab44dcd32))
* pipelines: add order by name and last run date ([#1624](https://github.com/BLSQ/openhexa-app/issues/1624)) ([28bde5d](https://github.com/BLSQ/openhexa-app/commit/28bde5dd164ccbed5cea18d30aef3173d27eee0c))
* subscription expiration (CONSOLE-113) ([#1612](https://github.com/BLSQ/openhexa-app/issues/1612)) ([8f61cd7](https://github.com/BLSQ/openhexa-app/commit/8f61cd7263c5c49dbfa2b03a364dbcb16e0e8a62))
* testing connections before saving(HEXA-992) ([#1621](https://github.com/BLSQ/openhexa-app/issues/1621)) ([fd38637](https://github.com/BLSQ/openhexa-app/commit/fd386370eed598993d0b6447959a860175b97c70))


### Bug Fixes

* Added toasts on managing members of organisation page (HEXA-1488) ([#1605](https://github.com/BLSQ/openhexa-app/issues/1605)) ([30e3ced](https://github.com/BLSQ/openhexa-app/commit/30e3ced3b5893b0dbcbd0f87f67509b19e864a94))
* display dataset columns in original order ([#1571](https://github.com/BLSQ/openhexa-app/issues/1571)) ([bb7966a](https://github.com/BLSQ/openhexa-app/commit/bb7966af92581b29255acc84585e98d7cb7e1698))
* Duplicated rows in the dataset explorer ([#1613](https://github.com/BLSQ/openhexa-app/issues/1613)) ([fc110c3](https://github.com/BLSQ/openhexa-app/commit/fc110c3550b4c9e2316f77c34776d516a572c7e1))
* hash service account tokens and show them only on creation  ([#1614](https://github.com/BLSQ/openhexa-app/issues/1614)) ([f0e763f](https://github.com/BLSQ/openhexa-app/commit/f0e763fc4cc8bb4d0587464d28ff7cdbfe22288f))
* migrations ([74eb041](https://github.com/BLSQ/openhexa-app/commit/74eb04109c51e9836f1c7d0bbaca7b34a5a714cf))
* pipeline dataset runs points to only latest version(Hexa 1327) ([#1602](https://github.com/BLSQ/openhexa-app/issues/1602)) ([93b128c](https://github.com/BLSQ/openhexa-app/commit/93b128c494d91eacf6f3d94b98d2b0025fbe0d9e))
* pipeline scheduling UX: crontab validator fix ([#1604](https://github.com/BLSQ/openhexa-app/issues/1604)) ([1cd0280](https://github.com/BLSQ/openhexa-app/commit/1cd02800c699ae172fde9d8b187c538ffd10136d))
* prevent error on enter key in spotlight search when no item is highlighted ([#1600](https://github.com/BLSQ/openhexa-app/issues/1600)) ([ae85fdf](https://github.com/BLSQ/openhexa-app/commit/ae85fdffc30dcd5bb701a3cbddc04dfc07602025))

## [3.1.1](https://github.com/BLSQ/openhexa-app/compare/3.1.0...3.1.1) (2026-02-06)


### Bug Fixes

* var name for template email ([9928966](https://github.com/BLSQ/openhexa-app/commit/9928966496f46bfbec66d181ccfd538d483ae627))

## [3.1.0](https://github.com/BLSQ/openhexa-app/compare/3.0.1...3.1.0) (2026-02-06)


### Features

* service account (CONSOLE-108) ([#1601](https://github.com/BLSQ/openhexa-app/issues/1601)) ([b5195cf](https://github.com/BLSQ/openhexa-app/commit/b5195cfba53af18ecec26d3fc054171bfca29bd9))


### Bug Fixes

* default params lost when upgrading form template (HEXA-1493) ([#1603](https://github.com/BLSQ/openhexa-app/issues/1603)) ([ef0d726](https://github.com/BLSQ/openhexa-app/commit/ef0d7262b1eab587465b25fed89a0d1ef9583d8a))
* enable scrolling in template creation when description is too long (HEXA-1444)([#1593](https://github.com/BLSQ/openhexa-app/issues/1593)) ([35d0da6](https://github.com/BLSQ/openhexa-app/commit/35d0da64d41d5c9098947f96dd2a187ab6278f2f))
* mail wording for servcie account creation of organization (CONSOLE-111) ([#1607](https://github.com/BLSQ/openhexa-app/issues/1607)) ([84852e1](https://github.com/BLSQ/openhexa-app/commit/84852e12b3b040476e21884e5df134502fa01ae5))
* redirect when org membership but no workspace (CONSOLE-111)([#1608](https://github.com/BLSQ/openhexa-app/issues/1608)) ([9fdcb4f](https://github.com/BLSQ/openhexa-app/commit/9fdcb4f1ef3700a761d5409ac0d84abde9196a0e))

## [3.0.1](https://github.com/BLSQ/openhexa-app/compare/3.0.0...3.0.1) (2026-02-03)


### Bug Fixes

* removed the version id from the url after deletion (HEXA-1494) ([#1595](https://github.com/BLSQ/openhexa-app/issues/1595)) ([2a1e31e](https://github.com/BLSQ/openhexa-app/commit/2a1e31e6602e20a491f082291c1770140217c047))

## [3.0.0](https://github.com/BLSQ/openhexa-app/compare/2.18.0...3.0.0) (2026-02-02)


### ⚠ BREAKING CHANGES

* organization shortname requirements (HEXA-1490) ([#1586](https://github.com/BLSQ/openhexa-app/issues/1586))

### Bug Fixes

* organization shortname requirements (HEXA-1490) ([#1586](https://github.com/BLSQ/openhexa-app/issues/1586)) ([fa6332d](https://github.com/BLSQ/openhexa-app/commit/fa6332d2cbaecda6b4db16d1ffb2cfd93f2717ed))

## [2.18.0](https://github.com/BLSQ/openhexa-app/compare/2.17.3...2.18.0) (2026-02-02)


### Features

* button to convert external collaborator to org member (HEXA-1481) ([#1579](https://github.com/BLSQ/openhexa-app/issues/1579)) ([0822d5b](https://github.com/BLSQ/openhexa-app/commit/0822d5be44f690560a69858e85fa22c936fca19e))
* Deleting Dataset versions (HEXA-1322) ([#1576](https://github.com/BLSQ/openhexa-app/issues/1576)) ([10694f7](https://github.com/BLSQ/openhexa-app/commit/10694f75c4b83d295779eb0c615d695a316f882d))


### Bug Fixes

* Hide create pipeline button for viewers(HEXA-1439) ([#1581](https://github.com/BLSQ/openhexa-app/issues/1581)) ([d44367c](https://github.com/BLSQ/openhexa-app/commit/d44367c4184a5648a05b45d3d88adde8a0275bba))
* read only user is working in demo but not prod (HEXA-1489) ([#1587](https://github.com/BLSQ/openhexa-app/issues/1587)) ([e4bcf51](https://github.com/BLSQ/openhexa-app/commit/e4bcf51ff5c1ef22499a7f97c6477d37803e43b9))

## [2.17.3](https://github.com/BLSQ/openhexa-app/compare/2.17.2...2.17.3) (2026-01-27)


### Bug Fixes

* creating workspace is failing because of read-only role creation (HEXA-1483) ([#1577](https://github.com/BLSQ/openhexa-app/issues/1577)) ([b7770d5](https://github.com/BLSQ/openhexa-app/commit/b7770d5e653905a7b6cb614866e9a5e89be61692))
* file upload with file picker is not working (HEXA-1484) [#1582](https://github.com/BLSQ/openhexa-app/issues/1582) ([9a74bc7](https://github.com/BLSQ/openhexa-app/commit/9a74bc7b6ccd514d38b2c2fcf5f5951b5a27231d))
* spotlight search Pipelines are shown multiple times when multiple tags (HEXA-1482) ([#1578](https://github.com/BLSQ/openhexa-app/issues/1578)) ([0401dea](https://github.com/BLSQ/openhexa-app/commit/0401dea6be1f5cf5901bb2d20e62205778131a8e))

## [2.17.2](https://github.com/BLSQ/openhexa-app/compare/2.17.1...2.17.2) (2026-01-26)


### Bug Fixes

* external collaborator notice should show for users without orgs + revisit create workspace permission (HEXA-1478, HEXA-1479) ([#1573](https://github.com/BLSQ/openhexa-app/issues/1573)) ([84c300b](https://github.com/BLSQ/openhexa-app/commit/84c300b2a3007ae7227d70baff51fdf2a7191bfc))

## [2.17.1](https://github.com/BLSQ/openhexa-app/compare/2.17.0...2.17.1) (2026-01-23)


### Bug Fixes

* database page isnt loading when views with a lot of rows is present (HEXA-1476) ([#1569](https://github.com/BLSQ/openhexa-app/issues/1569)) ([5355457](https://github.com/BLSQ/openhexa-app/commit/53554577a9bbbd916db28d795ad1780936e3afcd))
* env variables are not passed to the frontend at runtime (HEXA-1477) ([#1568](https://github.com/BLSQ/openhexa-app/issues/1568)) ([4475659](https://github.com/BLSQ/openhexa-app/commit/447565949888ca3f5e769b472873a099293d1b90))

## [2.17.0](https://github.com/BLSQ/openhexa-app/compare/2.16.1...2.17.0) (2026-01-21)


### Features

* External collaborators (HEXA-1421) ([#1465](https://github.com/BLSQ/openhexa-app/issues/1465)) ([83eaf8f](https://github.com/BLSQ/openhexa-app/commit/83eaf8f9cee5b1ec9cd6a66ee61fb6d446b4b212))
* sign up page (HEXA-1474) ([#1555](https://github.com/BLSQ/openhexa-app/issues/1555)) ([806ef98](https://github.com/BLSQ/openhexa-app/commit/806ef98e7e9dec96c69cd06e5aca8280028e9b4f))
* UI in OH for usage and limits and a link to the console (SAAS-45) ([#1557](https://github.com/BLSQ/openhexa-app/issues/1557)) ([289d805](https://github.com/BLSQ/openhexa-app/commit/289d805d1728c82c0b5754e450df99dcc13e8959))


### Bug Fixes

* improve filename display with proper truncation and tooltips ([#1562](https://github.com/BLSQ/openhexa-app/issues/1562)) ([7e3c117](https://github.com/BLSQ/openhexa-app/commit/7e3c117ac3671001488bcb38b4274b014dd82469))

## [2.16.1](https://github.com/BLSQ/openhexa-app/compare/2.16.0...2.16.1) (2026-01-19)


### Bug Fixes

* create read-only role migration ([#1560](https://github.com/BLSQ/openhexa-app/issues/1560)) ([f14cdeb](https://github.com/BLSQ/openhexa-app/commit/f14cdebd2928af5d8bfc50f7d99643040311afeb))

## [2.16.0](https://github.com/BLSQ/openhexa-app/compare/2.15.0...2.16.0) (2026-01-19)


### Features

* create/update organization endpoints, usage and limits (SAAS-43, SAAS-44) ([#1554](https://github.com/BLSQ/openhexa-app/issues/1554)) ([3cfcaa7](https://github.com/BLSQ/openhexa-app/commit/3cfcaa76d38cc588a29539a4a9d5e9fbad96ea07))
* pipelines page users can filter on the state of the last run (HEXA-1465) ([#1548](https://github.com/BLSQ/openhexa-app/issues/1548)) ([2d85e45](https://github.com/BLSQ/openhexa-app/commit/2d85e4567d9137c430bfd407396784f07f7498ed))
* read only user for workspace DBs (HEXA-1173) ([#1553](https://github.com/BLSQ/openhexa-app/issues/1553)) ([7b064bc](https://github.com/BLSQ/openhexa-app/commit/7b064bc3c5463e53cb26fbb8d066b6256d2f9fd1))
* support upload of folders (HEXA-1403) ([#1546](https://github.com/BLSQ/openhexa-app/issues/1546)) ([6ca9369](https://github.com/BLSQ/openhexa-app/commit/6ca93698c96b50fe7ae9fd9a82888a8d69871e07))


### Bug Fixes

* add maximum width to pipeline description for better readability ([#1545](https://github.com/BLSQ/openhexa-app/issues/1545)) ([3b9520a](https://github.com/BLSQ/openhexa-app/commit/3b9520a4f0d1395626735c59a943839104f19587))
* adjust pipeline_runner batch sizes ([#1544](https://github.com/BLSQ/openhexa-app/issues/1544)) ([d5d5b00](https://github.com/BLSQ/openhexa-app/commit/d5d5b00e24fb464545e2f0acadeed3bfdb8ca4a9))
* reap forked pipeline runner processes on exit (HEXA-1467) ([#1551](https://github.com/BLSQ/openhexa-app/issues/1551)) ([3761445](https://github.com/BLSQ/openhexa-app/commit/376144560f5231113b9573a80f15abcb7e45771e))
* scope global search and workspace switch to org + improve search UI (HEXA-1468) ([#1549](https://github.com/BLSQ/openhexa-app/issues/1549)) ([d5c5c7b](https://github.com/BLSQ/openhexa-app/commit/d5c5c7b1ed905a0b3bf320329faa9b21ff01cadf))
* sidebar hydration errors (HEXA-1400) ([#1542](https://github.com/BLSQ/openhexa-app/issues/1542)) ([cf96ccb](https://github.com/BLSQ/openhexa-app/commit/cf96ccb722c1282b8d06386f43bde5e187dc825b))
* superset spammy errors & sunset external url by 31 March 2026 ([#1540](https://github.com/BLSQ/openhexa-app/issues/1540)) ([81ca95b](https://github.com/BLSQ/openhexa-app/commit/81ca95ba0f994d45d40301d9d7abbcfb3fc5825d))
* support json in Markdown ([#1538](https://github.com/BLSQ/openhexa-app/issues/1538)) ([2e041c9](https://github.com/BLSQ/openhexa-app/commit/2e041c972ae8a791beab04dac6369ab1ad65eb50))

## [2.15.0](https://github.com/BLSQ/openhexa-app/compare/2.14.0...2.15.0) (2025-12-17)


### Features

* html pipeline run outputs to be opened in a new tab (HEXA-1251) ([#1527](https://github.com/BLSQ/openhexa-app/issues/1527)) ([c0a12d4](https://github.com/BLSQ/openhexa-app/commit/c0a12d4b0d556703bd1f6d060dc4f939afa75d42))
* succeeded pipelines but with errors in logs should show a flag next to status  (HEXA-1456)  ([#1531](https://github.com/BLSQ/openhexa-app/issues/1531)) ([5eff106](https://github.com/BLSQ/openhexa-app/commit/5eff10650d323f17f9fdcc3991cb6a606ff775c4))


### Bug Fixes

* add a create pipeline button to the template page view ([#1530](https://github.com/BLSQ/openhexa-app/issues/1530)) ([b038369](https://github.com/BLSQ/openhexa-app/commit/b0383690ecf6096d79c8492f6c87d6baa76c32b4))
* adjust header padding for improved layout consistency (HEXA-1460) ([#1535](https://github.com/BLSQ/openhexa-app/issues/1535)) ([3e48a05](https://github.com/BLSQ/openhexa-app/commit/3e48a0559479aa5839fde894a541d01bcfccd0cb))
* minor UI issue with long organization names ([#1528](https://github.com/BLSQ/openhexa-app/issues/1528)) ([6847b9c](https://github.com/BLSQ/openhexa-app/commit/6847b9c91f811372a1e5a939ffa1f6144b5f3b09))
* pipeline creation modal UI improvement (HEXA-1450) ([#1534](https://github.com/BLSQ/openhexa-app/issues/1534)) ([1218c41](https://github.com/BLSQ/openhexa-app/commit/1218c4196a91d4abb882235469d060a2c363099f))
* pushing default value of pipeline parameters from defined value to none doesn't work (HEXA-1459) ([#1533](https://github.com/BLSQ/openhexa-app/issues/1533)) ([ff72ca5](https://github.com/BLSQ/openhexa-app/commit/ff72ca50796e5ac9f22250115ab16585d9821935))
* remove container names from docker-compose configuration ([#1532](https://github.com/BLSQ/openhexa-app/issues/1532)) ([e2aff5e](https://github.com/BLSQ/openhexa-app/commit/e2aff5efd84275529c87fd19569681ec6a012ca5))
* runtime config is deprecated (HEXA-1461) ([#1537](https://github.com/BLSQ/openhexa-app/issues/1537)) ([7bb3ba2](https://github.com/BLSQ/openhexa-app/commit/7bb3ba2164422db96f0413cae6c674d4a8abb544))
* small UI issue with dataset layout ([#1529](https://github.com/BLSQ/openhexa-app/issues/1529)) ([87d035e](https://github.com/BLSQ/openhexa-app/commit/87d035ee4f56bacd82758e43c977eed070129563))

## [2.14.0](https://github.com/BLSQ/openhexa-app/compare/2.13.2...2.14.0) (2025-12-15)


### Features

* add organisation to superset instance webapp ([#1500](https://github.com/BLSQ/openhexa-app/issues/1500)) ([7d6374a](https://github.com/BLSQ/openhexa-app/commit/7d6374a3004b001068abcde618d9b8399042b2e5))
* extend webapp types ([#1501](https://github.com/BLSQ/openhexa-app/issues/1501)) ([e962968](https://github.com/BLSQ/openhexa-app/commit/e9629682a5bc38c3b20e98321c075a0dce660ff7))
* move the search bar from sidebar to header (HEXA-1375) ([#1514](https://github.com/BLSQ/openhexa-app/issues/1514)) ([1de03b1](https://github.com/BLSQ/openhexa-app/commit/1de03b15efe3558a738a6511080253d651a9d261))
* move the user settings to the sidebar bottom (HEXA-1375) ([#1515](https://github.com/BLSQ/openhexa-app/issues/1515)) ([5eed438](https://github.com/BLSQ/openhexa-app/commit/5eed4382a5623c1181f0bb24a68c85c3e5ee08d6))
* new Workspace switcher + minor org UI improvements (HEXA-1375) ([#1521](https://github.com/BLSQ/openhexa-app/issues/1521)) ([8c88f14](https://github.com/BLSQ/openhexa-app/commit/8c88f149cda69cd13960ad8ee32aa879dd32144c))
* skip run if pipeline is already running for scheduld pipelines ([#1489](https://github.com/BLSQ/openhexa-app/issues/1489)) ([6e2b03c](https://github.com/BLSQ/openhexa-app/commit/6e2b03cc257735afb36a4895e7529bf74e305bd6))


### Bug Fixes

* global UI/UX improvements ([#1518](https://github.com/BLSQ/openhexa-app/issues/1518)) ([b7eddba](https://github.com/BLSQ/openhexa-app/commit/b7eddba5d7c2d71733c41948f243f9db86b05dab))
* reduce pipeline runner memory usage by 80% (from ~120MB to ~20MB per run) (HEXA-1453) ([#1524](https://github.com/BLSQ/openhexa-app/issues/1524)) ([5c4a64b](https://github.com/BLSQ/openhexa-app/commit/5c4a64be502f8c785bc79dde2003ce090b97bdd7))
* run pipeline dialog intempestive loader (HEXA-1452) ([#1519](https://github.com/BLSQ/openhexa-app/issues/1519)) ([9639087](https://github.com/BLSQ/openhexa-app/commit/9639087d8f05b0335226946f79fb2a89f33ffb60))

## [2.13.2](https://github.com/BLSQ/openhexa-app/compare/2.13.1...2.13.2) (2025-12-04)


### Bug Fixes

* pipeline runner django.db.utils.OperationalError: server closed the connection unexpectedly ([#1511](https://github.com/BLSQ/openhexa-app/issues/1511)) ([5d09a68](https://github.com/BLSQ/openhexa-app/commit/5d09a6836d7dafcd75cb6edf012c2a7d2a3c59f8))

## [2.13.1](https://github.com/BLSQ/openhexa-app/compare/2.13.0...2.13.1) (2025-12-04)


### Bug Fixes

* pipeline runner reattachement should support missing pod (HEXA-1447) ([107d44c](https://github.com/BLSQ/openhexa-app/commit/107d44c0595106c3999a1af91d3898b08f31db2c))
* pipeline runner should support heavier load (HEXA-1448) ([9963f9a](https://github.com/BLSQ/openhexa-app/commit/9963f9a9e3e3c9a7c3937e00f0e20d6475b05a65))

## [2.13.0](https://github.com/BLSQ/openhexa-app/compare/2.12.3...2.13.0) (2025-12-02)


### Features

* Set limitations on the workspace DB upon creation ([#1496](https://github.com/BLSQ/openhexa-app/issues/1496)) (HEXA-1418) ([bda10fb](https://github.com/BLSQ/openhexa-app/commit/bda10fb9f940a26b9513be9744bc3f1fea5abdec))


### Bug Fixes

* pod name should comply with kubernetes requirements (HEXA-1446) ([#1503](https://github.com/BLSQ/openhexa-app/issues/1503)) ([de918be](https://github.com/BLSQ/openhexa-app/commit/de918be5064bada77cc596284f00181a2297efd4))

## [2.12.3](https://github.com/BLSQ/openhexa-app/compare/2.12.2...2.12.3) (2025-11-28)


### Bug Fixes

* Pipelines with multiple tags were shown multiple times ([#1492](https://github.com/BLSQ/openhexa-app/issues/1492)) (HEXA-1445) ([490e6c8](https://github.com/BLSQ/openhexa-app/commit/490e6c8e188d2e740c066a159750a514584c6365))

## [2.12.2](https://github.com/BLSQ/openhexa-app/compare/2.12.1...2.12.2) (2025-11-24)


### Bug Fixes

* Small improvement on pipeline templates filters ([#1484](https://github.com/BLSQ/openhexa-app/issues/1484)) ([8a5776d](https://github.com/BLSQ/openhexa-app/commit/8a5776d5d7702e4a9555e9c0ac2923f3156ded52))

## [2.12.1](https://github.com/BLSQ/openhexa-app/compare/2.12.0...2.12.1) (2025-11-20)


### Bug Fixes

* Force new release ([0643b15](https://github.com/BLSQ/openhexa-app/commit/0643b15016c639a0c5d2cff3b3077bc357a6132f))

## [2.12.0](https://github.com/BLSQ/openhexa-app/compare/2.11.0...2.12.0) (2025-11-19)


### Features

* add publisher property to template pipelines  ([#1439](https://github.com/BLSQ/openhexa-app/issues/1439)) ([abcdb0c](https://github.com/BLSQ/openhexa-app/commit/abcdb0c26bb5b6448d4bbfa40f4ba03ca30fce95))

## [2.11.0](https://github.com/BLSQ/openhexa-app/compare/2.10.0...2.11.0) (2025-11-19)


### Features

* Add application_name parameter to Postgres connections from Pipelines (HEXA-1419) ([#1460](https://github.com/BLSQ/openhexa-app/issues/1460)) ([d91b83b](https://github.com/BLSQ/openhexa-app/commit/d91b83b5c34390141fae976b9cf95e60643b97df))
* expose public key used to deliver jwt token ([#1464](https://github.com/BLSQ/openhexa-app/issues/1464)) ([2f06e50](https://github.com/BLSQ/openhexa-app/commit/2f06e5077b5e9aaa8a2c4438c7ca3a9592540d79))
* implements shortcuts app and extend webapps with shortcuts ([#1453](https://github.com/BLSQ/openhexa-app/issues/1453)) ([e7c7b7b](https://github.com/BLSQ/openhexa-app/commit/e7c7b7b07a76bc38d3b4a56fb644fe6131751de6))
* refactor the pipelines runner process to be stateless (HEXA-1417) ([#1463](https://github.com/BLSQ/openhexa-app/issues/1463)) ([6eaea5e](https://github.com/BLSQ/openhexa-app/commit/6eaea5e64c2a70195b12cba5977215e021cad43c))


### Bug Fixes

* add CNAME file to docs directory for GitHub Pages deployment ([fce4bfc](https://github.com/BLSQ/openhexa-app/commit/fce4bfce4b0c446085b12d3d21eddae3a837c0e0))
* configure mkdocs to properly serve documentation site ([#1478](https://github.com/BLSQ/openhexa-app/issues/1478)) ([748e2e9](https://github.com/BLSQ/openhexa-app/commit/748e2e973178483350444175534b8ef68edc2480))
* jupyter lab pod not starting due to lack of workspace membership (HEXA-1392) ([#1458](https://github.com/BLSQ/openhexa-app/issues/1458)) ([2c5867a](https://github.com/BLSQ/openhexa-app/commit/2c5867a06a07efb91813f1e2c94a977b5a651548))
* remove empty elemnts from documentation ([f5ef6ff](https://github.com/BLSQ/openhexa-app/commit/f5ef6ffe322bdb0e7a619574dba92e399fd8fd4d))
* remove Spanish and Portuguese translations, keep only English and French ([f48e812](https://github.com/BLSQ/openhexa-app/commit/f48e8126c469730f393f169a0c6640c60b424573))

## [2.10.0](https://github.com/BLSQ/openhexa-app/compare/2.9.1...2.10.0) (2025-11-03)


### Features

* as an organization owner or admin i want to manage the organization settings (PATHWAYS-967) ([#1456](https://github.com/BLSQ/openhexa-app/issues/1456)) ([28be58a](https://github.com/BLSQ/openhexa-app/commit/28be58a7c519b7bef4bcc41a7b1e85ffb5aac491))

## [2.9.1](https://github.com/BLSQ/openhexa-app/compare/2.9.0...2.9.1) (2025-10-30)


### Bug Fixes

* templates should be taken globally ([#1454](https://github.com/BLSQ/openhexa-app/issues/1454)) ([743985b](https://github.com/BLSQ/openhexa-app/commit/743985ba709e3c0b335dbf65032465a1a50b86c5))

## [2.9.0](https://github.com/BLSQ/openhexa-app/compare/2.8.0...2.9.0) (2025-10-30)


### Features

* add workspace scoping for pipeline tag search similar as in pipeline tempaltes ([#1451](https://github.com/BLSQ/openhexa-app/issues/1451)) ([db6a1fa](https://github.com/BLSQ/openhexa-app/commit/db6a1fae1cadc6a2f2be0116dc5c9f65aa893272))


### Bug Fixes

* add distinct to fix tags join ([#1448](https://github.com/BLSQ/openhexa-app/issues/1448)) ([1556684](https://github.com/BLSQ/openhexa-app/commit/1556684e8f2025c18d837d35f073fd2fb2ae19a2))
* redirects from organization pages after removing the feature flag  ([#1450](https://github.com/BLSQ/openhexa-app/issues/1450)) ([8e78ebc](https://github.com/BLSQ/openhexa-app/commit/8e78ebc5cad448d07cb955f706cff635ab857970))

## [2.8.0](https://github.com/BLSQ/openhexa-app/compare/2.7.1...2.8.0) (2025-10-29)


### Features

* add issueWorkspaceToken endpoint to generate a JWT token ([#1446](https://github.com/BLSQ/openhexa-app/issues/1446)) ([41c5292](https://github.com/BLSQ/openhexa-app/commit/41c5292d145a721ec96979af114c3a2ed3446a20))
* enable pipeline template sorting with a generic approach ([#1433](https://github.com/BLSQ/openhexa-app/issues/1433)) ([6e7862f](https://github.com/BLSQ/openhexa-app/commit/6e7862f8f91fc70e208088cd91f5b41ef094ac52))


### Bug Fixes

* pipeline runner zombie reaper should kill runners with meaningful message and status (HEXA-1413) ([#1445](https://github.com/BLSQ/openhexa-app/issues/1445)) ([e908ff5](https://github.com/BLSQ/openhexa-app/commit/e908ff50093f55f1143f2141ab4f14a48ae9dc6e))

## [2.7.1](https://github.com/BLSQ/openhexa-app/compare/2.7.0...2.7.1) (2025-10-28)


### Bug Fixes

* allow superusers to see pipelines in a workspace they are not member of (HEXA-1407) ([#1442](https://github.com/BLSQ/openhexa-app/issues/1442)) ([9432e0c](https://github.com/BLSQ/openhexa-app/commit/9432e0c44aeca8d2868d64102353ea2258b7e94b))

## [2.7.0](https://github.com/BLSQ/openhexa-app/compare/2.6.2...2.7.0) (2025-10-27)


### Features

* add download code to templates ([#1412](https://github.com/BLSQ/openhexa-app/issues/1412)) ([115a07e](https://github.com/BLSQ/openhexa-app/commit/115a07e98c9811aadd27c74e5c8c61fd76f218f7))
* extend tags and functional types to template pipelines ([#1405](https://github.com/BLSQ/openhexa-app/issues/1405)) ([150cf64](https://github.com/BLSQ/openhexa-app/commit/150cf641bce01aa1d772f4fdbcb87a76dcf78d35))
* remove feature flag of Organization ([#1429](https://github.com/BLSQ/openhexa-app/issues/1429)) ([021f4bb](https://github.com/BLSQ/openhexa-app/commit/021f4bbf3a5c0ee7e19ac9d44a157c6e15aebdcb))


### Bug Fixes

* add a loader to direct workspace invitation query + optimize a little bit the query ([#1431](https://github.com/BLSQ/openhexa-app/issues/1431)) ([b61e8b0](https://github.com/BLSQ/openhexa-app/commit/b61e8b085fd960d076379551295d1375af9ea70a))
* apollo version (HEXA-1370)([#1440](https://github.com/BLSQ/openhexa-app/issues/1440)) ([8fe7b37](https://github.com/BLSQ/openhexa-app/commit/8fe7b37d5ab31c931440363c9843cf89a3369270))
* pipeline heartbeat resolver (HEXA-1406) ([#1441](https://github.com/BLSQ/openhexa-app/issues/1441)) ([fba6aef](https://github.com/BLSQ/openhexa-app/commit/fba6aef9d7000cc706d35c28877e2a0e1f688627))
* pipelines should have access to organization shared dataset (PATHWAYS-869) ([#1435](https://github.com/BLSQ/openhexa-app/issues/1435)) ([8950017](https://github.com/BLSQ/openhexa-app/commit/8950017d273074b0d5278a060fa1aae2ff036ed1))
* Renovate pip-compile dependency detection ([#1428](https://github.com/BLSQ/openhexa-app/issues/1428)) ([8d0d1e6](https://github.com/BLSQ/openhexa-app/commit/8d0d1e6235902c67900d124d6ac250ec25d0bf02))
* superusers should be able to access all datasets (HEXA-1396) ([#1427](https://github.com/BLSQ/openhexa-app/issues/1427)) ([5d288f2](https://github.com/BLSQ/openhexa-app/commit/5d288f21725095079f4bb7ac7d60558f11dc3490))

## [2.6.2](https://github.com/BLSQ/openhexa-app/compare/2.6.1...2.6.2) (2025-10-16)


### Bug Fixes

* Update openhexa sdk + toolbox dependencies ([#1424](https://github.com/BLSQ/openhexa-app/issues/1424)) ([39fa255](https://github.com/BLSQ/openhexa-app/commit/39fa255d769a28e359c52a6aaeba0efbe571678a))

## [2.6.1](https://github.com/BLSQ/openhexa-app/compare/2.6.0...2.6.1) (2025-10-15)


### Bug Fixes

* add a warning message when deleting access to org admins/owners (HEXA-1384) ([#1418](https://github.com/BLSQ/openhexa-app/issues/1418)) ([3d815cb](https://github.com/BLSQ/openhexa-app/commit/3d815cbbba07434d4d05f0d510a955c10cb27251))
* truncate dataset name in the org page ([#1423](https://github.com/BLSQ/openhexa-app/issues/1423))(PATHWAYS-982) ([40f0397](https://github.com/BLSQ/openhexa-app/commit/40f0397d4828976fcec38144442fce51937108b6))

## [2.6.0](https://github.com/BLSQ/openhexa-app/compare/2.5.1...2.6.0) (2025-10-14)


### Features

* enhance pipelines page with new columns and filtering options ([#1404](https://github.com/BLSQ/openhexa-app/issues/1404)) ([4c50ede](https://github.com/BLSQ/openhexa-app/commit/4c50ede20c718029f15dfc3efa4fa613ed0d8113))


### Bug Fixes

* buttons for archive and workspace settings should be disabled if no permissions (PATHWAYS-949) ([#1400](https://github.com/BLSQ/openhexa-app/issues/1400)) ([d6993e9](https://github.com/BLSQ/openhexa-app/commit/d6993e94f8472513bbdd9fd90fb7731d90394d31))
* combobox wrongly set to readonly ([#1407](https://github.com/BLSQ/openhexa-app/issues/1407)) ([842b4c5](https://github.com/BLSQ/openhexa-app/commit/842b4c55a284286fdcdac075fc4e45d3bf597d9c))
* dataset page of organization is slow to load (PATHWAYS-945) ([#1406](https://github.com/BLSQ/openhexa-app/issues/1406)) ([2dfa385](https://github.com/BLSQ/openhexa-app/commit/2dfa3851cbf1d689b936df0b78121b9a3e101a63))
* improve logging for the pipeline heartbeat mechanism + share config to run pipelines on kubernetes locally (HEXA-1386) ([#1395](https://github.com/BLSQ/openhexa-app/issues/1395)) ([f9fcdc2](https://github.com/BLSQ/openhexa-app/commit/f9fcdc2c64201896495f9df451966036f51bdaae))
* inconsistent pending invitations information (HEXA-1390) ([#1408](https://github.com/BLSQ/openhexa-app/issues/1408)) ([5aea352](https://github.com/BLSQ/openhexa-app/commit/5aea352c8fdd238279b350ce83737f5052fde434))
* invite gmail clips the resources section for some reason (PATHWAYS-942) ([#1403](https://github.com/BLSQ/openhexa-app/issues/1403)) ([e9417c8](https://github.com/BLSQ/openhexa-app/commit/e9417c84541d7c7b3166eb0c15091867827a029e))
* superuser permission when not org admin/owner (HEXA-1383) ([#1397](https://github.com/BLSQ/openhexa-app/issues/1397)) ([99962b7](https://github.com/BLSQ/openhexa-app/commit/99962b7d51bec3c71481ef21104815d60521d5c6))
* workspace admins should be able to create workspaces (HEXA-1387) ([#1402](https://github.com/BLSQ/openhexa-app/issues/1402)) ([91c06f5](https://github.com/BLSQ/openhexa-app/commit/91c06f5953ed9abdda8ee38f6da797e4825574ee))

## [2.5.1](https://github.com/BLSQ/openhexa-app/compare/2.5.0...2.5.1) (2025-10-02)


### Reverts

* changes in logging ([d805529](https://github.com/BLSQ/openhexa-app/commit/d80552991ee78ab2f707017f52a972dda6105fae))

## [2.5.0](https://github.com/BLSQ/openhexa-app/compare/2.4.0...2.5.0) (2025-10-02)


### Features

* extend sentry logging ([64f984c](https://github.com/BLSQ/openhexa-app/commit/64f984cbb3c6e79552304b4b987807e757a5f74d))
* **pipelines:** add functional type to pipelines  ([#1380](https://github.com/BLSQ/openhexa-app/issues/1380)) ([9f339c1](https://github.com/BLSQ/openhexa-app/commit/9f339c11b3f507e54ca747f3ad334e205a7f3f03))


### Bug Fixes

* inviting workspace should default to none access level (PATHWAYS-941) ([#1387](https://github.com/BLSQ/openhexa-app/issues/1387)) ([5fb23c7](https://github.com/BLSQ/openhexa-app/commit/5fb23c7c715fcbb20968734fddd0cfc24b689f26))
* Object of type UUID is not JSON serializable for mixpanel events on organization emails ([#1393](https://github.com/BLSQ/openhexa-app/issues/1393)) ([30c3369](https://github.com/BLSQ/openhexa-app/commit/30c3369e015899cdbd090c838067e4ec257a0698))
* update dataset version changelog when switching versions ([#1389](https://github.com/BLSQ/openhexa-app/issues/1389)) ([906e4b8](https://github.com/BLSQ/openhexa-app/commit/906e4b82b5d46d74a47efe843dbdbafc279e674b))

## [2.4.0](https://github.com/BLSQ/openhexa-app/compare/2.3.5...2.4.0) (2025-09-26)


### Features

* enable org admins and owners to do any actions a workspace admin or editor can do (PATHWAYS-891) ([#1378](https://github.com/BLSQ/openhexa-app/issues/1378)) ([39b1260](https://github.com/BLSQ/openhexa-app/commit/39b1260bf25c067469f68db8dc47ae3217591b74))
* enable org admins and owners to see all assets a workspace admin or editor can do (PATHWAYS-914) ([#1379](https://github.com/BLSQ/openhexa-app/issues/1379)) ([c417a08](https://github.com/BLSQ/openhexa-app/commit/c417a08658c27565f7a56bb09d39a8979f985cc8))
* feature flag for workspace creation ([#1374](https://github.com/BLSQ/openhexa-app/issues/1374)) ([23a367c](https://github.com/BLSQ/openhexa-app/commit/23a367c7ad43c9f3979c23ae4c3705466edb7284))
* filter member by role (PATHWAYS-882) ([#1384](https://github.com/BLSQ/openhexa-app/issues/1384)) ([7a0fee1](https://github.com/BLSQ/openhexa-app/commit/7a0fee154fe1cead998fe29c038e04e986ef5dca))
* **pipelines:** add tags to pipelines (HEXA-1298) ([#1368](https://github.com/BLSQ/openhexa-app/issues/1368)) ([f97a6f9](https://github.com/BLSQ/openhexa-app/commit/f97a6f9d2a0e6a761ad07c03a5fd01720d09912f))
* searchable workspaces in the org page + list/card view (PATHWAYS-882) ([#1383](https://github.com/BLSQ/openhexa-app/issues/1383)) ([5673861](https://github.com/BLSQ/openhexa-app/commit/56738619dbaec58bf2a1c0c6584e0a0408e243dc))


### Bug Fixes

* Allow workspaces DB host to be overridden ([#1377](https://github.com/BLSQ/openhexa-app/issues/1377)) ([632b961](https://github.com/BLSQ/openhexa-app/commit/632b96180ca3dbd10a4518919872953b38217d29))
* dataset view is constrained to the workspaces where the org admin is explicitly assigned (PATHWAYS-890) ([#1360](https://github.com/BLSQ/openhexa-app/issues/1360)) ([65f191d](https://github.com/BLSQ/openhexa-app/commit/65f191dac39cf49188aa38adfd080c76bdc5f7d9))
* hydration error on pipeline run page, time in srr is not equal to time in client (HEXA-1361) ([#1376](https://github.com/BLSQ/openhexa-app/issues/1376)) ([b1ca789](https://github.com/BLSQ/openhexa-app/commit/b1ca789801e9194c74ef804c136aff3aa03cccd5))
* prettier config and pretty all files in the repo (HEXA-1371) ([#1372](https://github.com/BLSQ/openhexa-app/issues/1372)) ([230af89](https://github.com/BLSQ/openhexa-app/commit/230af892461e163160c1d61380fffb9fbd6bc38f))
* too many workspaces in the invite for admin owners (PATHWAYS-940) ([#1386](https://github.com/BLSQ/openhexa-app/issues/1386)) ([18d5718](https://github.com/BLSQ/openhexa-app/commit/18d5718be98e31e0284eb3a6cc60c4cd35a86594))
* truncation of organization names and toast on success invitation (PATHWAYS-882) ([#1382](https://github.com/BLSQ/openhexa-app/issues/1382)) ([c725b6c](https://github.com/BLSQ/openhexa-app/commit/c725b6c57bbb9563198efa63c8156f341e2f2e5c))

## [2.3.5](https://github.com/BLSQ/openhexa-app/compare/2.3.4...2.3.5) (2025-09-18)


### Bug Fixes

* UI of the code editor is moving on file modification and error (HEXA-1365) ([#1369](https://github.com/BLSQ/openhexa-app/issues/1369)) ([71184fa](https://github.com/BLSQ/openhexa-app/commit/71184fa56450d6e11b16b7df22f3432cf152f327))

## [2.3.4](https://github.com/BLSQ/openhexa-app/compare/2.3.3...2.3.4) (2025-09-15)


### Bug Fixes

* viewing certain succeeded pipeline runs result in 500 errors (HEXA-1368) ([#1366](https://github.com/BLSQ/openhexa-app/issues/1366)) ([ed59dad](https://github.com/BLSQ/openhexa-app/commit/ed59dad40836bd893f52653fec850c88eaa76ae4))

## [2.3.3](https://github.com/BLSQ/openhexa-app/compare/2.3.2...2.3.3) (2025-09-15)


### Bug Fixes

* dataset link by slug should have a fallback to any of the dataset with the slug shared with the workspace (HEXA-1367) ([#1363](https://github.com/BLSQ/openhexa-app/issues/1363)) ([0d455ff](https://github.com/BLSQ/openhexa-app/commit/0d455ff3876cdbbc09827b5ef02b568bad1d1517))
* url of dataset when searching (PATHWAYS-895) ([#1361](https://github.com/BLSQ/openhexa-app/issues/1361)) ([a6966d6](https://github.com/BLSQ/openhexa-app/commit/a6966d6f0219937c77a972c0ba3dfe79433303c4))
* Viewing certain succeeded pipeline runs result in 500 errors (HEXA-1368) ([#1365](https://github.com/BLSQ/openhexa-app/issues/1365)) ([f8eb140](https://github.com/BLSQ/openhexa-app/commit/f8eb14078042959ef0bb7519b6a2b7685ffd454c))

## [2.3.2](https://github.com/BLSQ/openhexa-app/compare/2.3.1...2.3.2) (2025-09-11)


### Bug Fixes

* **deps:** update dependency express-http-proxy to v2.1.2 ([#1349](https://github.com/BLSQ/openhexa-app/issues/1349)) ([5af2eaf](https://github.com/BLSQ/openhexa-app/commit/5af2eaf9cf47c99ebad2729d67512cef81168c97))
* editing pipeline code in the browser should keep the parameters (HEXA-1364) ([#1358](https://github.com/BLSQ/openhexa-app/issues/1358)) ([770a018](https://github.com/BLSQ/openhexa-app/commit/770a0187bd3bbb37a6008c19383339f1bc0c74d8))
* File paths for folder creation and file upload ([#1359](https://github.com/BLSQ/openhexa-app/issues/1359)) ([55525fb](https://github.com/BLSQ/openhexa-app/commit/55525fbd9b0120125dd7aa4e9399911f60d4860d))

## [2.3.1](https://github.com/BLSQ/openhexa-app/compare/2.3.0...2.3.1) (2025-09-09)


### Bug Fixes

* Inconsistent behavior when dataset is published at the org level (PATHWAYS-888) ([#1351](https://github.com/BLSQ/openhexa-app/issues/1351)) ([a20249c](https://github.com/BLSQ/openhexa-app/commit/a20249c00bc1456b5fed411e774decb2c2e81f1b))

## [2.3.0](https://github.com/BLSQ/openhexa-app/compare/2.2.0...2.3.0) (2025-09-09)


### Features

* File browser parameter ([#1333](https://github.com/BLSQ/openhexa-app/issues/1333)) ([6c1e29d](https://github.com/BLSQ/openhexa-app/commit/6c1e29d440d9c0844638b80f49d8b1e43dc03460))


### Bug Fixes

* **deps:** update dependency @mdxeditor/editor to v3.43.0 ([#1345](https://github.com/BLSQ/openhexa-app/issues/1345)) ([a1cfcc7](https://github.com/BLSQ/openhexa-app/commit/a1cfcc7de9ec3e7d0af6423f184f90d871745c38))
* **deps:** update dependency i18next to v25.5.2 ([#1346](https://github.com/BLSQ/openhexa-app/issues/1346)) ([50af974](https://github.com/BLSQ/openhexa-app/commit/50af974bfed2f79482b2ae2435529537cd0a929e))
* **deps:** update nextjs monorepo to v15.5.2 ([#1341](https://github.com/BLSQ/openhexa-app/issues/1341)) ([2a63cd6](https://github.com/BLSQ/openhexa-app/commit/2a63cd6f4745065821fbfac15aa80082f140c602))

## [2.2.0](https://github.com/BLSQ/openhexa-app/compare/2.1.0...2.2.0) (2025-09-08)


### Features

* **organization:** F4 - Internal dataset governance (PATHWAYS-809, HEXA-1349) ([#1325](https://github.com/BLSQ/openhexa-app/issues/1325)) ([9bb3353](https://github.com/BLSQ/openhexa-app/commit/9bb3353ecc3dadc4d3a4d6157bfcb333eb891df6))
* **Organization:** list of all datasets in the organization landing page (PATHWAYS-866) ([#1326](https://github.com/BLSQ/openhexa-app/issues/1326)) ([9dd1940](https://github.com/BLSQ/openhexa-app/commit/9dd194096b71c9923b3f41d23aa14771dc9a516d))
* **pipelines:** update pipelines from template toggle PATHWAYS-635 ([#1324](https://github.com/BLSQ/openhexa-app/issues/1324)) ([e780f95](https://github.com/BLSQ/openhexa-app/commit/e780f95cf04d3b381a056c7f6ee27021536a03d0))


### Bug Fixes

* Admin and organization owners should have access to all workspaces in the organization (PATHWAYS-842) ([#1327](https://github.com/BLSQ/openhexa-app/issues/1327)) ([ae42512](https://github.com/BLSQ/openhexa-app/commit/ae425120c13b11403f3d892170415abd2a71c9eb))
* apollo deprecated config after dependency upgrade (HEXA-1357) ([#1337](https://github.com/BLSQ/openhexa-app/issues/1337)) ([ef46518](https://github.com/BLSQ/openhexa-app/commit/ef465189cf47fcb625a053a1e6a493f0706abe9b))
* **deps:** update dependency @apollo/client to v3.14.0 ([#1312](https://github.com/BLSQ/openhexa-app/issues/1312)) ([847692e](https://github.com/BLSQ/openhexa-app/commit/847692e2198d9d7bf931edfd05e5bdfe8cfe1371))
* **deps:** update dependency @types/node to v22.18.1 ([#1321](https://github.com/BLSQ/openhexa-app/issues/1321)) ([4efadb8](https://github.com/BLSQ/openhexa-app/commit/4efadb8965a6c3bd3c70d65b8bc18c41e3db7277))
* **deps:** update dependency @types/react to v18.3.24 ([#1317](https://github.com/BLSQ/openhexa-app/issues/1317)) ([d9e0211](https://github.com/BLSQ/openhexa-app/commit/d9e0211750c4f71f0297ba791ffef155d03f6658))
* **deps:** update dependency cron-parser to v5.3.1 ([#1334](https://github.com/BLSQ/openhexa-app/issues/1334)) ([8ddb3ce](https://github.com/BLSQ/openhexa-app/commit/8ddb3ce4c1a4222a7d3e0f0733dc038acc3c3656))
* **deps:** update dependency i18next to v25.4.2 ([#1318](https://github.com/BLSQ/openhexa-app/issues/1318)) ([bc743d3](https://github.com/BLSQ/openhexa-app/commit/bc743d3c0b23f0964b7708b3bb3283642cfb13ae))
* **deps:** update dependency luxon to v3.7.2 ([#1335](https://github.com/BLSQ/openhexa-app/issues/1335)) ([ab39637](https://github.com/BLSQ/openhexa-app/commit/ab3963768107f04692b184ec399fc30f5a7335bf))
* **deps:** update dependency react-i18next to v15.7.2 ([#1319](https://github.com/BLSQ/openhexa-app/issues/1319)) ([c198687](https://github.com/BLSQ/openhexa-app/commit/c19868702e9c4d443587e017b90deb8e4415fb46))
* **deps:** update dependency react-i18next to v15.7.3 ([#1340](https://github.com/BLSQ/openhexa-app/issues/1340)) ([89e65c0](https://github.com/BLSQ/openhexa-app/commit/89e65c05ef63365212fe835e581e6e594319dee3))
* **deps:** update dependency typescript to v5.9.2 ([#1309](https://github.com/BLSQ/openhexa-app/issues/1309)) ([cf33919](https://github.com/BLSQ/openhexa-app/commit/cf339193ff71ae74c94cf25ff528908b6ee3c133))
* **deps:** update nextjs monorepo to v15.5.0 ([#1310](https://github.com/BLSQ/openhexa-app/issues/1310)) ([666fa5f](https://github.com/BLSQ/openhexa-app/commit/666fa5f55b3aa40c6ae089789eac97d037fb518d))
* images in emails are not shown correctly, at least in gmail (HEXA-1351) ([#1328](https://github.com/BLSQ/openhexa-app/issues/1328)) ([3347c1e](https://github.com/BLSQ/openhexa-app/commit/3347c1e5d05d7c153e3e52b54af12d847ca61281))
* new org admin should have admin permissions on workspaces by default (PATHWAYS-879) ([#1329](https://github.com/BLSQ/openhexa-app/issues/1329)) ([b30a437](https://github.com/BLSQ/openhexa-app/commit/b30a43764bae5054c707f52ce97069089ff9c902))
* permissions and redirect when revoking access to a shared dataset (HEXA-1353) ([#1338](https://github.com/BLSQ/openhexa-app/issues/1338)) ([90d7bc6](https://github.com/BLSQ/openhexa-app/commit/90d7bc6d56f30e0b30de28d0a4aa23e726f41f1f))
* when inviting new users in the organization no suggestion should be made to prevent leaking users emails (PATHWAYS-843) ([#1336](https://github.com/BLSQ/openhexa-app/issues/1336)) ([d14c410](https://github.com/BLSQ/openhexa-app/commit/d14c41000b1949cfecbdcf13be4a0ec1aa4498a7))

## [2.1.0](https://github.com/BLSQ/openhexa-app/compare/2.0.0...2.1.0) (2025-08-21)


### Features

* workspace specific configuration (PATHWAYS-634 ) ([#1283](https://github.com/BLSQ/openhexa-app/issues/1283)) ([09cf074](https://github.com/BLSQ/openhexa-app/commit/09cf074972c1ba6e6caebf5cb417bec6e1c0a2c1))


### Bug Fixes

* **deps:** update dependency @mdxeditor/editor to v3.42.0 ([#1300](https://github.com/BLSQ/openhexa-app/issues/1300)) ([5760ad0](https://github.com/BLSQ/openhexa-app/commit/5760ad097860ac8194437f54062b1c7c5ce52349))
* **deps:** update dependency @types/node to v22.17.2 ([#1302](https://github.com/BLSQ/openhexa-app/issues/1302)) ([cdefe13](https://github.com/BLSQ/openhexa-app/commit/cdefe13da2718b5830161c7e6b3d6276185772ef))
* **deps:** update dependency @uiw/react-codemirror to v4.25.1 ([#1304](https://github.com/BLSQ/openhexa-app/issues/1304)) ([7e393af](https://github.com/BLSQ/openhexa-app/commit/7e393af30eb0c6c0abf28024fb7373f54c0d3c4d))
* **deps:** update dependency i18next to v25.4.0 ([#1306](https://github.com/BLSQ/openhexa-app/issues/1306)) ([2e10075](https://github.com/BLSQ/openhexa-app/commit/2e10075c2bf2657f3f9db57c8522ddaa2c40dd13))
* **deps:** update dependency react-i18next to v15.7.1 ([#1307](https://github.com/BLSQ/openhexa-app/issues/1307)) ([f80f9d9](https://github.com/BLSQ/openhexa-app/commit/f80f9d9484a20feae03a0306973db6f4e42a7c3c))
* UI organization issues (PATHWAYS-834) ([#1308](https://github.com/BLSQ/openhexa-app/issues/1308)) ([0c672d1](https://github.com/BLSQ/openhexa-app/commit/0c672d1686f52dc7ecfc0d82002f6deb8799df63))

## [2.0.0](https://github.com/BLSQ/openhexa-app/compare/1.14.0...2.0.0) (2025-08-20)


### ⚠ BREAKING CHANGES

* Manage users at the Organization level (PATHWAYS-631) ([#1272](https://github.com/BLSQ/openhexa-app/issues/1272))

### Features

* edit pipeline Python code from the UI  🎉 (HEXA-1341) ([#1278](https://github.com/BLSQ/openhexa-app/issues/1278)) ([fc4c77d](https://github.com/BLSQ/openhexa-app/commit/fc4c77d2f7669b5f9479a3577a9071e1c84cfa0c))
* Manage users at the Organization level (PATHWAYS-631) ([#1272](https://github.com/BLSQ/openhexa-app/issues/1272)) ([85dfac9](https://github.com/BLSQ/openhexa-app/commit/85dfac9d5028b30adf0415a64b64d104a05cde21))


### Bug Fixes

* **dataset:** wraps long filename to display download button, PATHWAYS-754 ([#1279](https://github.com/BLSQ/openhexa-app/issues/1279)) ([70511fa](https://github.com/BLSQ/openhexa-app/commit/70511faa4c458ba7cb1669add2a4d413ce657429))
* **deps:** update dependency @apollo/client to v3.13.9 ([#1292](https://github.com/BLSQ/openhexa-app/issues/1292)) ([2cb70ff](https://github.com/BLSQ/openhexa-app/commit/2cb70fffd9a00ee08a5ae8bc03f09f714cd4009d))
* **deps:** update dependency @headlessui/react to v2.2.7 ([#1293](https://github.com/BLSQ/openhexa-app/issues/1293)) ([6c4e0e0](https://github.com/BLSQ/openhexa-app/commit/6c4e0e0361114889a5918f94f0de9cd0a01bbc1d))
* **deps:** update dependency @sentry/nextjs to v9.46.0 ([#1267](https://github.com/BLSQ/openhexa-app/issues/1267)) ([f0e21c6](https://github.com/BLSQ/openhexa-app/commit/f0e21c6a93a57e6c8d8f7ad8323f22725a7274d4))
* **deps:** update dependency cookies-next to v6.1.0 ([#1268](https://github.com/BLSQ/openhexa-app/issues/1268)) ([4c12e3d](https://github.com/BLSQ/openhexa-app/commit/4c12e3d447b426d831d63aecf9bd88695598cf20))
* **deps:** update dependency i18next to v25.3.6 ([#1294](https://github.com/BLSQ/openhexa-app/issues/1294)) ([5dccfd6](https://github.com/BLSQ/openhexa-app/commit/5dccfd6c31705df56621f423416f2b46483f06c1))
* **deps:** update dependency linkify-react to v4.3.2 ([#1295](https://github.com/BLSQ/openhexa-app/issues/1295)) ([2a040d9](https://github.com/BLSQ/openhexa-app/commit/2a040d9a23910549a1863634754024cb9fd21bcf))
* **deps:** update dependency luxon to v3.7.1 ([#1270](https://github.com/BLSQ/openhexa-app/issues/1270)) ([4e18dc2](https://github.com/BLSQ/openhexa-app/commit/4e18dc2bc1e95ae666ca44f3e4dc93f6f13df8ed))
* **deps:** update dependency react-i18next to v15.6.1 ([#1271](https://github.com/BLSQ/openhexa-app/issues/1271)) ([8e1f6bb](https://github.com/BLSQ/openhexa-app/commit/8e1f6bbbaa7377c38b646991e83ea399d21bca80))
* **deps:** update graphqlcodegenerator monorepo ([#1185](https://github.com/BLSQ/openhexa-app/issues/1185)) ([5bbbbf8](https://github.com/BLSQ/openhexa-app/commit/5bbbbf8bc349b984cf3291b0ab6c0437b0ae1e33))
* Minor improvements to Pipeline Templates UI and Admin (HEXA-1338, HEXA-1339, HEXA-1340) ([#1276](https://github.com/BLSQ/openhexa-app/issues/1276)) ([e3828c9](https://github.com/BLSQ/openhexa-app/commit/e3828c9102c5c82398a09c71d07f193517d90487))

## [1.14.0](https://github.com/BLSQ/openhexa-app/compare/1.13.0...1.14.0) (2025-07-17)


### Features

* as a user i want to view the code of the template (HEXA-1309) ([#1254](https://github.com/BLSQ/openhexa-app/issues/1254)) ([22e2bb0](https://github.com/BLSQ/openhexa-app/commit/22e2bb0ce6298514ccf343b71baf875877cbd634))


### Bug Fixes

* add paging to dataset files (HEXA-1329 ) ([#1241](https://github.com/BLSQ/openhexa-app/issues/1241)) ([c3ee15e](https://github.com/BLSQ/openhexa-app/commit/c3ee15e1a9bf3f27b3bf0145869cc5d911f20d8b))
* Allow Superset dashboard in web apps ([#1264](https://github.com/BLSQ/openhexa-app/issues/1264)) ([be2c1ef](https://github.com/BLSQ/openhexa-app/commit/be2c1ef0f73a8f626c337228e643d50d3936df2e))
* codegen generation issue  ([#1253](https://github.com/BLSQ/openhexa-app/issues/1253)) ([902c3bb](https://github.com/BLSQ/openhexa-app/commit/902c3bb48da1fcd2d7f48985d3afe1884ba2a820))
* **deps:** update dependency @mdxeditor/editor to v3.39.1 ([#1257](https://github.com/BLSQ/openhexa-app/issues/1257)) ([e11090d](https://github.com/BLSQ/openhexa-app/commit/e11090d59ccc1047862ade11ddb9040ab196f321))
* **deps:** update dependency @sentry/nextjs to v9.38.0 ([#1258](https://github.com/BLSQ/openhexa-app/issues/1258)) ([84464cb](https://github.com/BLSQ/openhexa-app/commit/84464cbcf877a2596cdada23d67e60abe0bc7e6f))
* **deps:** update dependency @types/node to v22.16.3 ([#1259](https://github.com/BLSQ/openhexa-app/issues/1259)) ([9753d12](https://github.com/BLSQ/openhexa-app/commit/9753d1223d596bdf98912f015e635b2285a6fc24))
* **deps:** update dependency @types/node to v22.16.4 ([#1266](https://github.com/BLSQ/openhexa-app/issues/1266)) ([f0730f4](https://github.com/BLSQ/openhexa-app/commit/f0730f4ae70a1eec5d572538fa18f8023af25634))
* **deps:** update dependency @uiw/react-codemirror to v4.24.1 ([#1261](https://github.com/BLSQ/openhexa-app/issues/1261)) ([86fcebf](https://github.com/BLSQ/openhexa-app/commit/86fcebf8e0abf39c1f34b588dc6b4e6f96b2558b))
* **deps:** update dependency dotenv to v16.6.1 ([#1262](https://github.com/BLSQ/openhexa-app/issues/1262)) ([0dc8ac8](https://github.com/BLSQ/openhexa-app/commit/0dc8ac8278638013709b434bf5611058eee7281c))
* **deps:** update dependency i18next to v25.3.2 ([#1263](https://github.com/BLSQ/openhexa-app/issues/1263)) ([2838c64](https://github.com/BLSQ/openhexa-app/commit/2838c641400370eec19a009eea8c032d705a625a))
* **deps:** update jest monorepo to v30 (major) ([#1209](https://github.com/BLSQ/openhexa-app/issues/1209)) ([50ebd48](https://github.com/BLSQ/openhexa-app/commit/50ebd486454bbbbb5c116dd8090e66cd921d8d3a))
* exposes pipeline code in kubernetes ([#1251](https://github.com/BLSQ/openhexa-app/issues/1251)) ([adc3199](https://github.com/BLSQ/openhexa-app/commit/adc319917811c507787b890a0f96f8e91e87b4e8))

## [1.13.0](https://github.com/BLSQ/openhexa-app/compare/1.12.1...1.13.0) (2025-07-09)


### Features

* View pipeline code (HEXA-1302) ([#1239](https://github.com/BLSQ/openhexa-app/issues/1239)) ([cb37aa3](https://github.com/BLSQ/openhexa-app/commit/cb37aa3b3bdba7f0872915629538b3fd675d8dcb))


### Bug Fixes

* **deps:** update nextjs monorepo to v15.3.5 ([#1244](https://github.com/BLSQ/openhexa-app/issues/1244)) ([6e1427b](https://github.com/BLSQ/openhexa-app/commit/6e1427b93071cfd065538a815d39414ffb852916))

## [1.12.1](https://github.com/BLSQ/openhexa-app/compare/1.12.0...1.12.1) (2025-07-08)


### Bug Fixes

* Allow OpenHEXA to embed itself, needed for Superset dashboard in Web Apps ([d0f1a63](https://github.com/BLSQ/openhexa-app/commit/d0f1a632b30d6210b93e8340f1ad569c162704e7))
* **deps:** update dependency @types/lodash to v4.17.20 ([#1243](https://github.com/BLSQ/openhexa-app/issues/1243)) ([d734113](https://github.com/BLSQ/openhexa-app/commit/d7341130c99c1fa21f6063281a6b1645b9d309a4))
* filter for user methods to support pipeline token for most methods (HEXA-1316 ) ([#1237](https://github.com/BLSQ/openhexa-app/issues/1237)) ([5fc18ec](https://github.com/BLSQ/openhexa-app/commit/5fc18ecf81dd2a7db8e0e2c72ba1641efed3177c))

## [1.12.0](https://github.com/BLSQ/openhexa-app/compare/1.11.0...1.12.0) (2025-06-30)


### Features

* F1 organizations landing page (PATHWAYS-557) ([#1190](https://github.com/BLSQ/openhexa-app/issues/1190)) ([f1b2d1c](https://github.com/BLSQ/openhexa-app/commit/f1b2d1c930db66d20cac8138c8d4052b919b26b4))
* F2 organization workspaces management (PATHWAYS-577) ([#1212](https://github.com/BLSQ/openhexa-app/issues/1212)) ([8dfd87a](https://github.com/BLSQ/openhexa-app/commit/8dfd87a5c4fcd0a58ae65cddb1fd6537a499fbc8))


### Bug Fixes

* click outside search bar ([#1210](https://github.com/BLSQ/openhexa-app/issues/1210)) ([37b90db](https://github.com/BLSQ/openhexa-app/commit/37b90db69543e3e1f699830170e9e6fc755a3f8c))
* **deps:** update dependency @codemirror/lang-json to v6.0.2 ([#1221](https://github.com/BLSQ/openhexa-app/issues/1221)) ([83501b9](https://github.com/BLSQ/openhexa-app/commit/83501b9e04f7ad17edb7c77d571e0d699a8bde69))
* **deps:** update dependency @mdxeditor/editor to v3.35.1 ([#1204](https://github.com/BLSQ/openhexa-app/issues/1204)) ([b25a457](https://github.com/BLSQ/openhexa-app/commit/b25a457cc4c86a201d136e00dd78ba02003d14c1))
* **deps:** update dependency @sentry/nextjs to v9.31.0 ([#1195](https://github.com/BLSQ/openhexa-app/issues/1195)) ([ba192fe](https://github.com/BLSQ/openhexa-app/commit/ba192febfd3c2f457c25259b97edb5dab33d0824))
* **deps:** update dependency @types/lodash to v4.17.19 ([#1222](https://github.com/BLSQ/openhexa-app/issues/1222)) ([dd6c31e](https://github.com/BLSQ/openhexa-app/commit/dd6c31e231144280c9dc6d8d156eda993fb9d70c))
* **deps:** update dependency @types/node to v22.15.31 ([#1207](https://github.com/BLSQ/openhexa-app/issues/1207)) ([9bb69b9](https://github.com/BLSQ/openhexa-app/commit/9bb69b9b249716ed5b9340bea4babdd4936db3fe))
* **deps:** update dependency @types/node to v22.15.33 ([#1224](https://github.com/BLSQ/openhexa-app/issues/1224)) ([80b3648](https://github.com/BLSQ/openhexa-app/commit/80b36489feb00286139651572989dcd79ea7a15b))
* **deps:** update dependency @types/node to v22.15.34 ([#1234](https://github.com/BLSQ/openhexa-app/issues/1234)) ([b6df484](https://github.com/BLSQ/openhexa-app/commit/b6df48477fa5004c1d0f10c637ca01afdded994e))
* **deps:** update dependency @uiw/react-codemirror to v4.23.13 ([#1208](https://github.com/BLSQ/openhexa-app/issues/1208)) ([00cce5b](https://github.com/BLSQ/openhexa-app/commit/00cce5b0ba59f64485e543dd6d7ae95ee55ce746))
* **deps:** update dependency @uiw/react-codemirror to v4.23.14 ([#1225](https://github.com/BLSQ/openhexa-app/issues/1225)) ([f14b831](https://github.com/BLSQ/openhexa-app/commit/f14b8310a594160bee4c15126b110a4601b589b8))
* **deps:** update dependency codemirror to v6.0.2 ([#1227](https://github.com/BLSQ/openhexa-app/issues/1227)) ([c38d25a](https://github.com/BLSQ/openhexa-app/commit/c38d25abfe92678c27eb37e01973536ad73f5bad))
* **deps:** update dependency cron-parser to v5.3.0 ([#1198](https://github.com/BLSQ/openhexa-app/issues/1198)) ([ee7c88e](https://github.com/BLSQ/openhexa-app/commit/ee7c88ed6aa6ca98a78054b5ce0ac620794be56b))
* **deps:** update dependency react-i18next to v15.5.3 ([#1228](https://github.com/BLSQ/openhexa-app/issues/1228)) ([76d671d](https://github.com/BLSQ/openhexa-app/commit/76d671d2d52c0516f6549a407cb307ca30d8b8eb))
* **deps:** update nextjs monorepo to v15.3.4 ([#1229](https://github.com/BLSQ/openhexa-app/issues/1229)) ([7816e11](https://github.com/BLSQ/openhexa-app/commit/7816e11e797e74b827dae3c3d2e71d6d76e0e674))
* New user invitation flow: fix small glitch and remove feature flag (HEXA-1296) ([b194a44](https://github.com/BLSQ/openhexa-app/commit/b194a44cc499c2cbddddf34ea4bf7446293c0cc4))

## [1.11.0](https://github.com/BLSQ/openhexa-app/compare/1.10.0...1.11.0) (2025-06-10)


### Features

* cleaner email invitation for existing ([#1187](https://github.com/BLSQ/openhexa-app/issues/1187)) ([d77d5cf](https://github.com/BLSQ/openhexa-app/commit/d77d5cf39f03b2d87cd452e7062a2908e671e7b1))


### Bug Fixes

* **deps:** update dependency @types/node to v22.15.30 ([#1189](https://github.com/BLSQ/openhexa-app/issues/1189)) ([a02eda9](https://github.com/BLSQ/openhexa-app/commit/a02eda9897d104e203fc9174f0caeda6d1df5f50))
* searching when changing page of results & UI glitch caused by z-index (HEXA-1293) ([#1200](https://github.com/BLSQ/openhexa-app/issues/1200)) ([ee79240](https://github.com/BLSQ/openhexa-app/commit/ee792401920a69b66dbc65e9013ff3440ba5ac5c))

## [1.10.0](https://github.com/BLSQ/openhexa-app/compare/1.9.1...1.10.0) (2025-06-05)


### Features

* Enable search bar by removing feature flag ([#1182](https://github.com/BLSQ/openhexa-app/issues/1182)) ([dc27321](https://github.com/BLSQ/openhexa-app/commit/dc273217a3f88767330ca043785dbc20149b4043))
* removed promotion content from email template ([#1179](https://github.com/BLSQ/openhexa-app/issues/1179)) ([50c07b5](https://github.com/BLSQ/openhexa-app/commit/50c07b537715adfaa00d31a35d835f2a585df426))


### Bug Fixes

* **deps:** update dependency @mdxeditor/editor to v3.35.0 ([#1172](https://github.com/BLSQ/openhexa-app/issues/1172)) ([626d390](https://github.com/BLSQ/openhexa-app/commit/626d3904315d66058832f0db2f6c36b6bd23e856))
* **deps:** update dependency @sentry/nextjs to v9.26.0 ([#1173](https://github.com/BLSQ/openhexa-app/issues/1173)) ([5444bf6](https://github.com/BLSQ/openhexa-app/commit/5444bf628a796f84e9c8c4889c296777c18e6030))
* **deps:** update dependency cookies-next to v6 ([#1175](https://github.com/BLSQ/openhexa-app/issues/1175)) ([2cec3dc](https://github.com/BLSQ/openhexa-app/commit/2cec3dccc0ecff9acd5237ea30b49257b57e5ad1))
* progress overlay ([#1183](https://github.com/BLSQ/openhexa-app/issues/1183)) ([96d2aa8](https://github.com/BLSQ/openhexa-app/commit/96d2aa84e86b1ad9ae196e162ba275735ad2a0e2))
* User search query not working on add member to workspace modal ([#1180](https://github.com/BLSQ/openhexa-app/issues/1180)) ([9bc1f38](https://github.com/BLSQ/openhexa-app/commit/9bc1f380d62c97003e764924741b0f7486556eb8))

## [1.9.1](https://github.com/BLSQ/openhexa-app/compare/1.9.0...1.9.1) (2025-06-03)


### Bug Fixes

* Add notebooks_server_hash and access_token to migration ([#1162](https://github.com/BLSQ/openhexa-app/issues/1162)) ([1d4ee4c](https://github.com/BLSQ/openhexa-app/commit/1d4ee4cf94f0d41a409bd85737100d5983f8035e))
* **deps:** update dependency @types/node to v22.15.29 ([#1168](https://github.com/BLSQ/openhexa-app/issues/1168)) ([de780a9](https://github.com/BLSQ/openhexa-app/commit/de780a9606f1cdad8f5cb33b353aec2b3b562489))
* **deps:** update nextjs monorepo to v15.3.3 ([#1170](https://github.com/BLSQ/openhexa-app/issues/1170)) ([c255c2e](https://github.com/BLSQ/openhexa-app/commit/c255c2e01644293be2a7d12e8be7970fb0733ccb))
* HEXA-1283 Remove deprecated `requiredStatusChecks`... ([#1176](https://github.com/BLSQ/openhexa-app/issues/1176)) ([0921aa2](https://github.com/BLSQ/openhexa-app/commit/0921aa274412acbaa8214f70463fe6cd9820dc09))
* revert "chore(deps): update graphqlcodegenerator monorepo ([#1165](https://github.com/BLSQ/openhexa-app/issues/1165))" ([#1177](https://github.com/BLSQ/openhexa-app/issues/1177)) ([1b205ca](https://github.com/BLSQ/openhexa-app/commit/1b205ca79e37526608047a4643e9cbdef64fd928))

## [1.9.0](https://github.com/BLSQ/openhexa-app/compare/1.8.2...1.9.0) (2025-06-02)


### Features

* add the source workspace in the template selection table (HEXA-1285 ) ([#1158](https://github.com/BLSQ/openhexa-app/issues/1158)) ([d15adaa](https://github.com/BLSQ/openhexa-app/commit/d15adaa320af91f26fe94d7139bb91cc8955c751))
* Simplify flow of adding/inviting members to workspaces ([#1123](https://github.com/BLSQ/openhexa-app/issues/1123)) ([d258052](https://github.com/BLSQ/openhexa-app/commit/d258052d60c7666e2b34c7fdda2729fbef3fbef4))


### Bug Fixes

* **deps:** update dependency @types/node to v22.15.23 ([#1152](https://github.com/BLSQ/openhexa-app/issues/1152)) ([63ae610](https://github.com/BLSQ/openhexa-app/commit/63ae61079bd2b806c91e2e061bb7549ff81a4495))
* **deps:** update dependency @types/react to v18.3.23 ([#1153](https://github.com/BLSQ/openhexa-app/issues/1153)) ([3f0b496](https://github.com/BLSQ/openhexa-app/commit/3f0b496ea4373f9c5327e7e967ff8092c31a323d))
* **deps:** update dependency i18next to v25.2.1 ([#1156](https://github.com/BLSQ/openhexa-app/issues/1156)) ([984d2b3](https://github.com/BLSQ/openhexa-app/commit/984d2b37c91510467800674a86af520bfdf13466))
* **deps:** update dependency react-hotkeys-hook to v5.1.0 ([#1147](https://github.com/BLSQ/openhexa-app/issues/1147)) ([173645a](https://github.com/BLSQ/openhexa-app/commit/173645a484cf706d8d51e97a7f420f07a1259164))
* **deps:** update linkifyjs monorepo to v4.3.1 ([#1148](https://github.com/BLSQ/openhexa-app/issues/1148)) ([00be4d7](https://github.com/BLSQ/openhexa-app/commit/00be4d71351c288fe262a7760963ca2b13ceff4d))
* overlay progress on initial page load ([#1144](https://github.com/BLSQ/openhexa-app/issues/1144)) ([b9e5e03](https://github.com/BLSQ/openhexa-app/commit/b9e5e03ea9b541cd18c2c35101b0381a8a46e198))
* revert codegen dependency upgrade ([#1159](https://github.com/BLSQ/openhexa-app/issues/1159)) ([f4fa37a](https://github.com/BLSQ/openhexa-app/commit/f4fa37a97728abb7f9d7340b9523d69f9e3a2db6))

## [1.8.2](https://github.com/BLSQ/openhexa-app/compare/1.8.1...1.8.2) (2025-05-23)


### Bug Fixes

* **deps:** update dependency react-i18next to v15.5.2 ([#1142](https://github.com/BLSQ/openhexa-app/issues/1142)) ([228fa2c](https://github.com/BLSQ/openhexa-app/commit/228fa2ce3ca0864c7725a899f21a256bdb0f2ad8))
* ignore hidden files in path of GCP (HEXA-1279) ([#1140](https://github.com/BLSQ/openhexa-app/issues/1140)) ([e172d14](https://github.com/BLSQ/openhexa-app/commit/e172d14cce3246925cec3b1c9eb481808ba9c770))

## [1.8.1](https://github.com/BLSQ/openhexa-app/compare/1.8.0...1.8.1) (2025-05-23)


### Bug Fixes

* **deps:** update dependency @headlessui/react to v2.2.4 ([#1135](https://github.com/BLSQ/openhexa-app/issues/1135)) ([5f57137](https://github.com/BLSQ/openhexa-app/commit/5f57137fdc3a3c46ce237ec954b6ab507d5b5400))
* **deps:** update dependency @types/lodash to v4.17.17 ([#1137](https://github.com/BLSQ/openhexa-app/issues/1137)) ([96fcad3](https://github.com/BLSQ/openhexa-app/commit/96fcad3772e71e9d52e5a5e56596baa9130fb997))
* **deps:** update dependency @types/node to v22.15.21 ([#1138](https://github.com/BLSQ/openhexa-app/issues/1138)) ([20e7bf5](https://github.com/BLSQ/openhexa-app/commit/20e7bf5d1d66ffd30ae37b868fa6d828a1a22178))
* **deps:** update dependency @types/react to v18.3.22 ([#1139](https://github.com/BLSQ/openhexa-app/issues/1139)) ([dccba39](https://github.com/BLSQ/openhexa-app/commit/dccba3931a3dd2f81be070586c96c80c31debfbc))
* ignore hidden files ([#1132](https://github.com/BLSQ/openhexa-app/issues/1132)) ([dbe0906](https://github.com/BLSQ/openhexa-app/commit/dbe09064be8e16f13a7a081e73645c055781504e))

## [1.8.0](https://github.com/BLSQ/openhexa-app/compare/1.7.1...1.8.0) (2025-05-22)


### Features

* remove dataset smart previewer feature flag (HEXA-1277) ([#1127](https://github.com/BLSQ/openhexa-app/issues/1127)) ([fbae842](https://github.com/BLSQ/openhexa-app/commit/fbae842d016c2e215d9845a0bbf5ca9d993f49e9))
* search bar UI improvements (HEXA-1276) ([#1129](https://github.com/BLSQ/openhexa-app/issues/1129)) ([85a0e0c](https://github.com/BLSQ/openhexa-app/commit/85a0e0cddd4e9ecff4ed340ae41827933d0b1227))


### Bug Fixes

* **deps:** update dependency @sentry/nextjs to v9.22.0 ([#1099](https://github.com/BLSQ/openhexa-app/issues/1099)) ([cd18d79](https://github.com/BLSQ/openhexa-app/commit/cd18d79c4ff98b73998456129da3d38618d8d7ad))
* **deps:** update dependency cron-parser to v5.2.0 ([#1100](https://github.com/BLSQ/openhexa-app/issues/1100)) ([37b8b2e](https://github.com/BLSQ/openhexa-app/commit/37b8b2ee08134e72f4b051077a5c2198afd78702))
* **deps:** update dependency cronstrue to v2.61.0 ([#1101](https://github.com/BLSQ/openhexa-app/issues/1101)) ([e05cc52](https://github.com/BLSQ/openhexa-app/commit/e05cc528aff4e0975680982f806578098e8fc91f))
* **deps:** update dependency i18next to v25.2.0 ([#1102](https://github.com/BLSQ/openhexa-app/issues/1102)) ([0ec155b](https://github.com/BLSQ/openhexa-app/commit/0ec155b5f7f8a134adc1905fabcb1c3bc742891e))
* profiling and sampling issue with infinity (HEXA-1278) ([#1126](https://github.com/BLSQ/openhexa-app/issues/1126)) ([2921abf](https://github.com/BLSQ/openhexa-app/commit/2921abfcce71f010e783625c003784fbff238ed3))

## [1.7.1](https://github.com/BLSQ/openhexa-app/compare/1.7.0...1.7.1) (2025-05-19)


### Bug Fixes

* file profiling is failing for only one cell in a column (HEXA-1275) ([#1124](https://github.com/BLSQ/openhexa-app/issues/1124)) ([884c468](https://github.com/BLSQ/openhexa-app/commit/884c468dd261b7e6e8b4d2135b662db26a8f70eb))

## [1.7.0](https://github.com/BLSQ/openhexa-app/compare/1.6.4...1.7.0) (2025-05-15)


### Features

* add last run status to pipeline grid view (HEXA-1268) ([#1121](https://github.com/BLSQ/openhexa-app/issues/1121)) ([fc63258](https://github.com/BLSQ/openhexa-app/commit/fc632582ba9c76648ba11ba18a47a619501ff013))


### Bug Fixes

* search bar flickering on scroll due to on hover styles (HEXA-1267) ([#1119](https://github.com/BLSQ/openhexa-app/issues/1119)) ([0e1d52c](https://github.com/BLSQ/openhexa-app/commit/0e1d52cf6b4a66867f96906081bcca929e9c5e88))

## [1.6.4](https://github.com/BLSQ/openhexa-app/compare/1.6.3...1.6.4) (2025-05-14)


### Bug Fixes

* **deps:** update dependency @types/node to v22.15.18 ([#1115](https://github.com/BLSQ/openhexa-app/issues/1115)) ([0eeb9fa](https://github.com/BLSQ/openhexa-app/commit/0eeb9fa50d2b3ca1641baae193dde814cf79ec44))
* Search bar : long name needs to be clamped, results scrollable (HEXA-1265) ([#1118](https://github.com/BLSQ/openhexa-app/issues/1118)) ([e91ab05](https://github.com/BLSQ/openhexa-app/commit/e91ab0510d238ab5077591988633c2ceb2dbaa50))

## [1.6.3](https://github.com/BLSQ/openhexa-app/compare/1.6.2...1.6.3) (2025-05-14)


### Bug Fixes

* Caching and SRR of pipelines (HEXA-1262) ([#1109](https://github.com/BLSQ/openhexa-app/issues/1109)) ([4621ad4](https://github.com/BLSQ/openhexa-app/commit/4621ad42a597dde4bb1ea0a88f22d19d0cc3c617))
* **deps:** update dependency @codemirror/lang-python to v6.2.1 ([#1112](https://github.com/BLSQ/openhexa-app/issues/1112)) ([ba08e59](https://github.com/BLSQ/openhexa-app/commit/ba08e597782bccb3e17fd991312a77432c5889d6))
* **deps:** update dependency @headlessui/react to v2.2.3 ([#1113](https://github.com/BLSQ/openhexa-app/issues/1113)) ([14a47ae](https://github.com/BLSQ/openhexa-app/commit/14a47aeced94033755b273f255d08afe28faaa6e))
* **deps:** update dependency @mdxeditor/editor to v3.32.3 ([#1114](https://github.com/BLSQ/openhexa-app/issues/1114)) ([91e5e95](https://github.com/BLSQ/openhexa-app/commit/91e5e95cffb708120d0078ad4f2b2027f022ff09))
* **superset:** Add missing view in the anonymous routes ([#1108](https://github.com/BLSQ/openhexa-app/issues/1108)) ([6f7ecf1](https://github.com/BLSQ/openhexa-app/commit/6f7ecf1d1e9e3bb51852b1a520aac8951c45abea))
* **tests:** Update jest snapshots ([c5189fc](https://github.com/BLSQ/openhexa-app/commit/c5189fc198c770221d462c24799eaf0d09004b58))
* The name of the latest version of a dataset cannot be edited (HEXA-1257) ([#1106](https://github.com/BLSQ/openhexa-app/issues/1106)) ([d428861](https://github.com/BLSQ/openhexa-app/commit/d428861c166c4fd2745e8568d0120656d44e7a67))
* web hook toggle can be changed while not in edit mode (HEXA-1264) ([#1110](https://github.com/BLSQ/openhexa-app/issues/1110)) ([9a3f195](https://github.com/BLSQ/openhexa-app/commit/9a3f195c49973f032cc2e47b445ac75574a6acbf))

## [1.6.2](https://github.com/BLSQ/openhexa-app/compare/1.6.1...1.6.2) (2025-05-13)


### Bug Fixes

* search bar, navigating to templates can fail because the user is not member of the workspace (HEXA-1261) ([#1104](https://github.com/BLSQ/openhexa-app/issues/1104)) ([4fc78ba](https://github.com/BLSQ/openhexa-app/commit/4fc78ba14ba72b8dbeb808bdb314579ef77a8945))

## [1.6.1](https://github.com/BLSQ/openhexa-app/compare/1.6.0...1.6.1) (2025-05-12)


### Bug Fixes

* Tailwind upgrade to &gt; 4.1.4 is breaking the backdrop of dialog (HEXA-1258) ([#1097](https://github.com/BLSQ/openhexa-app/issues/1097)) ([c2fa80d](https://github.com/BLSQ/openhexa-app/commit/c2fa80df08ef265896160adbf543c9d99e4dced6))

## [1.6.0](https://github.com/BLSQ/openhexa-app/compare/1.5.0...1.6.0) (2025-05-12)


### Features

* search bar (HEXA-1232, HEXA-1246) ([#1030](https://github.com/BLSQ/openhexa-app/issues/1030)) ([b3832c5](https://github.com/BLSQ/openhexa-app/commit/b3832c52cb4d7de03c158cc244d3f7860494feaa))


### Bug Fixes

* **deps:** update dependency @types/react to v18.3.21 ([#1082](https://github.com/BLSQ/openhexa-app/issues/1082)) ([197a8a4](https://github.com/BLSQ/openhexa-app/commit/197a8a4121a6c4fb8183b2881a80761f266a60f6))
* **deps:** update dependency @uiw/react-codemirror to v4.23.12 ([#1085](https://github.com/BLSQ/openhexa-app/issues/1085)) ([783901e](https://github.com/BLSQ/openhexa-app/commit/783901e9de618cd187bd845582b58be859f756dd))
* **deps:** update nextjs monorepo to v15.3.2 ([#1086](https://github.com/BLSQ/openhexa-app/issues/1086)) ([1683d25](https://github.com/BLSQ/openhexa-app/commit/1683d25fbce574b529aa272165af003cb6925493))

## [1.5.0](https://github.com/BLSQ/openhexa-app/compare/1.4.0...1.5.0) (2025-05-08)


### Features

* as a user i want to see summary stats of the numeric columns (PATHWAYS-313)  ([#1067](https://github.com/BLSQ/openhexa-app/issues/1067)) ([f0db51c](https://github.com/BLSQ/openhexa-app/commit/f0db51c6c04d93a73f56ed20692d5ed9e10560ab))
* list view of pipelines like for templates (HEXA-1247) ([#1066](https://github.com/BLSQ/openhexa-app/issues/1066)) ([d0f3753](https://github.com/BLSQ/openhexa-app/commit/d0f3753fa8597f7c8e918de3bbe9b52e756dc28d))


### Bug Fixes

* **deps:** update dependency @mdxeditor/editor to v3.32.2 ([#1060](https://github.com/BLSQ/openhexa-app/issues/1060)) ([3e677d7](https://github.com/BLSQ/openhexa-app/commit/3e677d7f1e044a0f1f7e5525f76bd4c964679e7c))
* **deps:** update dependency @sentry/nextjs to v9.16.1 ([#1062](https://github.com/BLSQ/openhexa-app/issues/1062)) ([94c7f0d](https://github.com/BLSQ/openhexa-app/commit/94c7f0d0ba1197d4a89c64dd67a3761dfbf9831b))
* **deps:** update dependency @types/node to v22.15.16 ([#1064](https://github.com/BLSQ/openhexa-app/issues/1064)) ([022e295](https://github.com/BLSQ/openhexa-app/commit/022e2955f27ced3282dbe2a818d3a7986920172f))
* **deps:** update dependency @types/node to v22.15.17 ([#1079](https://github.com/BLSQ/openhexa-app/issues/1079)) ([78f0907](https://github.com/BLSQ/openhexa-app/commit/78f0907baaae13d91f51ac37f4112e9cbfa936ae))
* **deps:** update dependency graphql to v16.11.0 ([#1065](https://github.com/BLSQ/openhexa-app/issues/1065)) ([78d5623](https://github.com/BLSQ/openhexa-app/commit/78d5623fd2e76948ae85aac2c2dad0150bb3ac11))
* Set uid & gid to 1000 by default ([#1070](https://github.com/BLSQ/openhexa-app/issues/1070)) ([c9971c0](https://github.com/BLSQ/openhexa-app/commit/c9971c0b6717e7ffaee0625f2ccfc7c459f9705a))

## [1.4.0](https://github.com/BLSQ/openhexa-app/compare/1.3.0...1.4.0) (2025-04-29)


### Features

* **email:** enhance email sending functionality with attachments and update email template to use inline images ([#1057](https://github.com/BLSQ/openhexa-app/issues/1057)) ([cd317eb](https://github.com/BLSQ/openhexa-app/commit/cd317ebd21c9cac5d8cdc9c8f938d67ef41873a8))


### Bug Fixes

* **deps:** update dependency @codemirror/lang-python to v6.2.0 ([#1056](https://github.com/BLSQ/openhexa-app/issues/1056)) ([743ccbb](https://github.com/BLSQ/openhexa-app/commit/743ccbb271d395877e157275026fb006b028a25a))
* **deps:** update dependency @uiw/react-codemirror to v4.23.11 ([#1054](https://github.com/BLSQ/openhexa-app/issues/1054)) ([cba2bf1](https://github.com/BLSQ/openhexa-app/commit/cba2bf13cbc3c4ccc8e4c4d3ebe4db2b0318117b))
* **deps:** update dependency i18next to v25.0.2 ([#1059](https://github.com/BLSQ/openhexa-app/issues/1059)) ([d531fe7](https://github.com/BLSQ/openhexa-app/commit/d531fe70594fd604e67707ea8fca3a478e23cea5))
* **deps:** update dependency react-i18next to v15.5.1 ([#1052](https://github.com/BLSQ/openhexa-app/issues/1052)) ([7e462d4](https://github.com/BLSQ/openhexa-app/commit/7e462d487ad2dbc396e44f643dbae02b61522832))
* Redirect the url already hosted on Vercel to the new one in Django. ([#1058](https://github.com/BLSQ/openhexa-app/issues/1058)) ([fb61fc9](https://github.com/BLSQ/openhexa-app/commit/fb61fc91db2205cb6d537e9fcb96399f47222ca8))

## [1.3.0](https://github.com/BLSQ/openhexa-app/compare/1.2.4...1.3.0) (2025-04-24)


### Features

* **dataset:** add markdown editor to dataset (HEXA-1204)  ([#1032](https://github.com/BLSQ/openhexa-app/issues/1032)) ([93df72a](https://github.com/BLSQ/openhexa-app/commit/93df72aa68779a165f00b7c5185512b549da688e))
* **pipeline:** adds pipeline editor to pipeline and template (HEXA-1202) ([#1031](https://github.com/BLSQ/openhexa-app/issues/1031)) ([0d3ea9e](https://github.com/BLSQ/openhexa-app/commit/0d3ea9e788f8403f5377cca84a542a7286591ee4))


### Bug Fixes

* **deps:** update dependency @apollo/client to v3.13.8 ([#1041](https://github.com/BLSQ/openhexa-app/issues/1041)) ([5648259](https://github.com/BLSQ/openhexa-app/commit/5648259f9c67bddf29ba516e6295da8297071cf7))
* **deps:** update dependency @headlessui/react to v2.2.2 ([#1039](https://github.com/BLSQ/openhexa-app/issues/1039)) ([00e7091](https://github.com/BLSQ/openhexa-app/commit/00e7091ed2b7d6aed5f371bebbe0244cff02ef9f))
* **deps:** update dependency @mdxeditor/editor to v3.30.1 ([#1044](https://github.com/BLSQ/openhexa-app/issues/1044)) ([c266a67](https://github.com/BLSQ/openhexa-app/commit/c266a6759a6795e6ef485c45649dd8514273771c))
* **deps:** update dependency i18next to v25.0.1 ([#1048](https://github.com/BLSQ/openhexa-app/issues/1048)) ([421a93c](https://github.com/BLSQ/openhexa-app/commit/421a93cb9371a1e6086bb4d853ba5e27927adb4a))
* **deps:** update nextjs monorepo to v15.3.1 ([#1042](https://github.com/BLSQ/openhexa-app/issues/1042)) ([c9d0cf8](https://github.com/BLSQ/openhexa-app/commit/c9d0cf8351b5be9bbbccd68e9e071f93080c0d83))
* fixe pipeline parameter update in version picker ([#1053](https://github.com/BLSQ/openhexa-app/issues/1053)) ([eda92a5](https://github.com/BLSQ/openhexa-app/commit/eda92a50cf89852f9ce6919f059fcdece404b4bc))

## [1.2.4](https://github.com/BLSQ/openhexa-app/compare/1.2.3...1.2.4) (2025-04-17)


### Bug Fixes

* **deps:** update dependency @sentry/nextjs to v9.13.0 ([#1033](https://github.com/BLSQ/openhexa-app/issues/1033)) ([27f1a80](https://github.com/BLSQ/openhexa-app/commit/27f1a8077cb69b1f91a99a1a1114956cf4764da3))
* **deps:** update dependency i18next to v25 ([#1025](https://github.com/BLSQ/openhexa-app/issues/1025)) ([a69b603](https://github.com/BLSQ/openhexa-app/commit/a69b603c1f91d180f0bb0cdfd0cebe70145b18f7))
* **DHIS2:** organisation_unit_levels did not support filters parameter OPENHEXA-1H1 ([#1036](https://github.com/BLSQ/openhexa-app/issues/1036)) ([e078366](https://github.com/BLSQ/openhexa-app/commit/e078366e801d60616f537865b63e765114d3ed2e))
* **mixpanel:** serilize ids for tracking emails ([#1035](https://github.com/BLSQ/openhexa-app/issues/1035)) ([7ce9bbd](https://github.com/BLSQ/openhexa-app/commit/7ce9bbd18ef3f4362c12aeb176067d958804fadc))

## [1.2.3](https://github.com/BLSQ/openhexa-app/compare/1.2.2...1.2.3) (2025-04-14)


### Bug Fixes

* **deps:** update dependency @mdxeditor/editor to v3.30.0 ([#1018](https://github.com/BLSQ/openhexa-app/issues/1018)) ([f6b0244](https://github.com/BLSQ/openhexa-app/commit/f6b024464e7ecb1854ba7d729507ab185bdb4bd0))
* **deps:** update dependency @tanstack/react-table to v8.21.3 ([#1024](https://github.com/BLSQ/openhexa-app/issues/1024)) ([23ee56b](https://github.com/BLSQ/openhexa-app/commit/23ee56bfb9ef7eb039286a69fe5468eb93389c57))
* **deps:** update dependency @types/node to v22.14.1 ([#1016](https://github.com/BLSQ/openhexa-app/issues/1016)) ([664a87a](https://github.com/BLSQ/openhexa-app/commit/664a87afbc360c27b575dfd2cb4a67cea127646a))

## [1.2.2](https://github.com/BLSQ/openhexa-app/compare/1.2.1...1.2.2) (2025-04-11)


### Bug Fixes

* **deps:** update dependency @apollo/client to v3.13.7 ([#1011](https://github.com/BLSQ/openhexa-app/issues/1011)) ([e1abdcb](https://github.com/BLSQ/openhexa-app/commit/e1abdcb947d9e7d75183a311ee8f898d1915fc21))
* **deps:** update dependency dotenv to v16.5.0 ([#1012](https://github.com/BLSQ/openhexa-app/issues/1012)) ([3aa6f5f](https://github.com/BLSQ/openhexa-app/commit/3aa6f5f6c3ccde965e0fafb389573b24b109b68b))
* **deps:** update dependency react-hotkeys-hook to v5 ([#1005](https://github.com/BLSQ/openhexa-app/issues/1005)) ([79d773a](https://github.com/BLSQ/openhexa-app/commit/79d773a04eb2393cd283170340e2ef670946ba67))
* **deps:** update nextjs monorepo to v15.3.0 ([#1008](https://github.com/BLSQ/openhexa-app/issues/1008)) ([6dacb14](https://github.com/BLSQ/openhexa-app/commit/6dacb1438b91a1e606d12a2a9d080e48e2ae8080))
* fixes reference to datasets ([#1013](https://github.com/BLSQ/openhexa-app/issues/1013)) ([a1d8f27](https://github.com/BLSQ/openhexa-app/commit/a1d8f27b5d66b1d3a96ac76a10767308517d5edf))
* remove double slash on images url in the mails ([#1004](https://github.com/BLSQ/openhexa-app/issues/1004)) ([883c8b3](https://github.com/BLSQ/openhexa-app/commit/883c8b3906f8af964963b870259286d82312e93d))

## [1.2.1](https://github.com/BLSQ/openhexa-app/compare/1.2.0...1.2.1) (2025-04-09)


### Bug Fixes

* **deps:** update dependency @mdxeditor/editor to v3.29.3 ([#1001](https://github.com/BLSQ/openhexa-app/issues/1001)) ([75d7ba7](https://github.com/BLSQ/openhexa-app/commit/75d7ba7dd18175d1758686a5e9ab079993ccf45e))
* **deps:** update dependency react-hotkeys-hook to v4.6.2 ([#1002](https://github.com/BLSQ/openhexa-app/issues/1002)) ([b94570e](https://github.com/BLSQ/openhexa-app/commit/b94570ebab58cd0a5b3fafc5eba5c72e6c258928))

## [1.2.0](https://github.com/BLSQ/openhexa-app/compare/1.1.0...1.2.0) (2025-04-09)


### Features

* Improve web apps ([#965](https://github.com/BLSQ/openhexa-app/issues/965)) ([81792b2](https://github.com/BLSQ/openhexa-app/commit/81792b2411eb59d0cfd26acc3fdbd24661a29915))


### Bug Fixes

* **deps:** update dependency @sentry/nextjs to v9.12.0 ([#997](https://github.com/BLSQ/openhexa-app/issues/997)) ([70c2a18](https://github.com/BLSQ/openhexa-app/commit/70c2a18bdf7c8890d696c66aa330a9636b395690))
* **deps:** update dependency cronstrue to v2.59.0 ([#1000](https://github.com/BLSQ/openhexa-app/issues/1000)) ([4c796fd](https://github.com/BLSQ/openhexa-app/commit/4c796fd4059943a1c3b3bc6241d0aedd1637b1ae))
* **deps:** update nextjs monorepo to v15.2.5 ([#999](https://github.com/BLSQ/openhexa-app/issues/999)) ([90c8bdb](https://github.com/BLSQ/openhexa-app/commit/90c8bdb23da50617be0e7f2ccc7d8f43723b0fa1))
* docker-compose ([#994](https://github.com/BLSQ/openhexa-app/issues/994)) ([8e9401e](https://github.com/BLSQ/openhexa-app/commit/8e9401e569e8fc35d95148fa5e7b6264c4467281))
* readme env handling ([#995](https://github.com/BLSQ/openhexa-app/issues/995)) ([ab2a0ff](https://github.com/BLSQ/openhexa-app/commit/ab2a0ff21dd2e6fa38f1f3770065dbc06410b51e))

## [1.1.0](https://github.com/BLSQ/openhexa-app/compare/1.0.2...1.1.0) (2025-04-08)


### Features

* add email tracking to mixpanel ([#972](https://github.com/BLSQ/openhexa-app/issues/972)) ([7fe09c5](https://github.com/BLSQ/openhexa-app/commit/7fe09c52911be4d78f874263650d61c1272b140c))


### Bug Fixes

* align markdown configuration with live demo of MDXEditor ([4331b12](https://github.com/BLSQ/openhexa-app/commit/4331b1278ea78ac4c18812721d8d072e35c7d651))
* **deps:** update dependency @apollo/client to v3.13.6 ([#978](https://github.com/BLSQ/openhexa-app/issues/978)) ([7bc666b](https://github.com/BLSQ/openhexa-app/commit/7bc666ba300e6d9679e313484faecc9697fa9cac))
* **deps:** update dependency @headlessui/react to v2.2.1 ([#979](https://github.com/BLSQ/openhexa-app/issues/979)) ([606c360](https://github.com/BLSQ/openhexa-app/commit/606c3603077f5cd9befc19100ac164f7b5ff295a))
* **deps:** update dependency @mdxeditor/editor to v3.29.2 ([#980](https://github.com/BLSQ/openhexa-app/issues/980)) ([75eb183](https://github.com/BLSQ/openhexa-app/commit/75eb18311b373f073ff82dd643c17077e47d197e))
* **deps:** update dependency @sentry/nextjs to v9.11.0 ([#983](https://github.com/BLSQ/openhexa-app/issues/983)) ([a2c6afb](https://github.com/BLSQ/openhexa-app/commit/a2c6afb637752bdb13c9d8442bfe749287dca6d6))
* **deps:** update dependency @types/node to v22.14.0 ([#984](https://github.com/BLSQ/openhexa-app/issues/984)) ([3663086](https://github.com/BLSQ/openhexa-app/commit/36630863f4c1c0101789ee60464fe0c408b64a02))
* **deps:** update dependency cron-parser to v5 ([#987](https://github.com/BLSQ/openhexa-app/issues/987)) ([00b4c30](https://github.com/BLSQ/openhexa-app/commit/00b4c30d8d0cace6aac7bb1447f053e601d4d80a))
* **deps:** update dependency cronstrue to v2.58.0 ([#985](https://github.com/BLSQ/openhexa-app/issues/985)) ([474204a](https://github.com/BLSQ/openhexa-app/commit/474204a876e15fb7268e60e911ef9c69f221587f))
* **deps:** update dependency typescript to v5.8.3 ([#981](https://github.com/BLSQ/openhexa-app/issues/981)) ([9ac2b01](https://github.com/BLSQ/openhexa-app/commit/9ac2b01463f4bcd5a247ddcf5ea339f5bb8ad9a5))
* **deps:** update react monorepo to v19 ([#988](https://github.com/BLSQ/openhexa-app/issues/988)) ([30a618e](https://github.com/BLSQ/openhexa-app/commit/30a618ebc3cafced1e20bbfe913d31f1ea2cf28f))
* react update + Fix docker-compose ([#991](https://github.com/BLSQ/openhexa-app/issues/991)) ([4f0ea46](https://github.com/BLSQ/openhexa-app/commit/4f0ea4634dae5ead37145fbbc485c5c321329a48))

## [1.0.2](https://github.com/BLSQ/openhexa-app/compare/1.0.1...1.0.2) (2025-04-03)


### Bug Fixes

* **release-please:** Version the root & set version in components using extra-files ([4ce9a04](https://github.com/BLSQ/openhexa-app/commit/4ce9a0404e16fc71a1ff5cd3fe083ba06d042615))
* Set component name for the packages + version all components at once ([f98a089](https://github.com/BLSQ/openhexa-app/commit/f98a089720ac6bb503acc97c1fe2781ca5f8e403))


### Miscellaneous Chores

* Release 1.0.2 ([4d6db41](https://github.com/BLSQ/openhexa-app/commit/4d6db4174e18d3cd296b58f20510daf3a9ccc227))

## Changelog

## Backend

For detailed changes in the backend, please refer to the [Backend Changelog](backend/CHANGELOG.md).

## Frontend

For detailed changes in the frontend, please refer to the [Frontend Changelog](frontend/CHANGELOG.md).
