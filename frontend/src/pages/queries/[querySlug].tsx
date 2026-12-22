import { ArrowDownTrayIcon } from "@heroicons/react/24/outline";
import Block from "core/components/Block";
import Spinner from "core/components/Spinner";
import { createGetServerSideProps } from "core/helpers/page";
import { NextPageWithLayout } from "core/helpers/types";
import PublicPageLayout from "core/layouts/public";
import { getMe } from "identity/helpers/auth";
import { useTranslation } from "next-i18next";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { toast } from "react-toastify";
import DataStudioResults from "workspaces/features/DataStudioEditor/DataStudioResults";
import { downloadSavedQueryCsv } from "workspaces/features/DataStudioEditor/downloadQueryCsv";
import { GHOST } from "workspaces/features/DataStudioEditor/toolbarStyles";
import {
  PublicSavedQueryPageDocument,
  PublicSavedQueryPageQuery,
  PublicSavedQueryPageQueryVariables,
  useExecuteSavedQueryLazyQuery,
  usePublicSavedQueryPageQuery,
} from "workspaces/graphql/queries.generated";
import {
  dataStudioRoutes,
  MAX_ROWS_OPTIONS,
} from "workspaces/helpers/dataStudio";

type PublicSavedQueryPageProps = {
  querySlug: string;
  loggedIn: boolean;
};

// Landing page of a saved query permalink. The query runs as soon as the page
// loads: there is nothing to edit here, so there is nothing to wait for either.
const PublicSavedQueryPage: NextPageWithLayout = ({
  querySlug,
  loggedIn,
}: PublicSavedQueryPageProps) => {
  const { t } = useTranslation();
  const { data } = usePublicSavedQueryPageQuery({
    variables: { slug: querySlug, loggedIn },
  });
  const [maxRows, setMaxRows] = useState(MAX_ROWS_OPTIONS[0]);
  const [exporting, setExporting] = useState(false);
  // Results are large and never read from the cache elsewhere; skip
  // normalisation so big result sets are not retained for the page lifetime.
  const [execute, { data: runData, loading, error }] =
    useExecuteSavedQueryLazyQuery({ fetchPolicy: "no-cache" });

  const run = useCallback(
    () => execute({ variables: { slug: querySlug, perPage: maxRows } }),
    [execute, querySlug, maxRows],
  );

  // On load, and again whenever the row cap changes: the cap is the only
  // control a visitor has over the run.
  useEffect(() => {
    run();
  }, [run]);

  const result = runData?.executeSavedQuery;
  const canExport = Boolean(result?.success && (result.rows?.length ?? 0) > 0);

  const exportCsv = async () => {
    if (exporting) {
      return;
    }
    setExporting(true);
    try {
      await downloadSavedQueryCsv(querySlug);
    } catch {
      toast.error(t("Could not export the query results. Please try again."));
    } finally {
      setExporting(false);
    }
  };

  if (!data?.publicSavedQuery) {
    return null;
  }
  const savedQuery = data.publicSavedQuery;
  const memberQuery = data.savedQueryBySlug;

  return (
    <PublicPageLayout title={savedQuery.name}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold text-gray-900">
          {savedQuery.name}
        </h1>
        {memberQuery && (
          <Link
            href={dataStudioRoutes(memberQuery.workspace.slug).query(
              memberQuery.slug,
            )}
            className="text-sm text-blue-600 hover:underline"
          >
            {t("Open in Data Studio")}
          </Link>
        )}
      </div>

      <Block>
        <Block.Content>
          {savedQuery.description ? (
            <p className="text-sm whitespace-pre-line text-gray-700">
              {savedQuery.description}
            </p>
          ) : (
            <p className="text-sm text-gray-500 italic">
              {t("No description")}
            </p>
          )}
        </Block.Content>
      </Block>

      <div className="flex h-[70vh] min-h-[420px] flex-col overflow-hidden rounded-md border bg-white shadow-xs">
        <div className="flex h-11 shrink-0 items-center justify-end gap-2 border-b border-gray-200 px-3">
          <label className="flex items-center gap-1.5 text-xs text-gray-500">
            {t("Max rows")}
            <select
              value={maxRows}
              disabled={loading}
              onChange={(event) => setMaxRows(Number(event.target.value))}
              className="h-8 rounded-md border border-gray-200 pr-7 pl-2 text-xs text-gray-700 outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
            >
              {MAX_ROWS_OPTIONS.map((option) => (
                <option key={option} value={option}>
                  {option.toLocaleString()}
                </option>
              ))}
            </select>
          </label>
          {/* The server re-run can take a while; reassure the visitor
                  right where they clicked. */}
          {exporting && (
            <span className="text-xs text-gray-400">
              {t("This may take a while")}
            </span>
          )}
          <button
            type="button"
            onClick={exportCsv}
            disabled={!canExport || exporting}
            className={GHOST}
          >
            {exporting ? (
              <>
                <Spinner size="xs" />
                {t("Exporting…")}
              </>
            ) : (
              <>
                <ArrowDownTrayIcon className="h-4 w-4" />
                {t("Export CSV")}
              </>
            )}
          </button>
        </div>
        <div className="min-h-0 flex-1">
          <DataStudioResults
            loading={loading}
            result={result}
            error={error}
            onRetry={run}
            widgetHint={false}
          />
        </div>
      </div>
    </PublicPageLayout>
  );
};

PublicSavedQueryPage.getLayout = (page) => page;

export const getServerSideProps = createGetServerSideProps({
  requireAuth: false,
  async getServerSideProps(ctx, client) {
    const querySlug = ctx.params!.querySlug as string;
    // `me` comes first: the query asks for a field that requires login.
    const me = await getMe(ctx);
    const loggedIn = Boolean(me?.user);
    const { data } = await client.query<
      PublicSavedQueryPageQuery,
      PublicSavedQueryPageQueryVariables
    >({
      query: PublicSavedQueryPageDocument,
      variables: { slug: querySlug, loggedIn },
    });

    if (data.publicSavedQuery) {
      return { props: { querySlug: data.publicSavedQuery.slug, loggedIn } };
    }

    // Only public queries have a permalink. Anyone who can see another one is a
    // member of its workspace, and the Data Studio is where they work with it.
    const memberQuery = data.savedQueryBySlug;
    if (memberQuery) {
      return {
        redirect: {
          permanent: false,
          destination: dataStudioRoutes(memberQuery.workspace.slug).query(
            memberQuery.slug,
          ),
        },
      };
    }

    // The query may exist but not be public: give anonymous visitors a chance
    // to log in before concluding it is not there.
    if (!loggedIn) {
      return {
        redirect: {
          permanent: false,
          destination: `/login?next=${encodeURIComponent(ctx.resolvedUrl)}`,
        },
      };
    }
    return { notFound: true };
  },
});

export default PublicSavedQueryPage;
