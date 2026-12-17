export type Maybe<T> = T | null;
export type InputMaybe<T> = Maybe<T>;
export type Exact<T extends { [key: string]: unknown }> = { [K in keyof T]: T[K] };
export type MakeOptional<T, K extends keyof T> = Omit<T, K> & { [SubKey in K]?: Maybe<T[SubKey]> };
export type MakeMaybe<T, K extends keyof T> = Omit<T, K> & { [SubKey in K]: Maybe<T[SubKey]> };
export type MakeEmpty<T extends { [key: string]: unknown }, K extends keyof T> = { [_ in K]?: never };
export type Incremental<T> = T | { [P in keyof T]?: P extends ' $fragmentName' | '__typename' ? T[P] : never };
/** All built-in and custom scalars, mapped to their actual values */
export type Scalars = {
  ID: { input: string; output: string; }
  String: { input: string; output: string; }
  Boolean: { input: boolean; output: boolean; }
  Int: { input: number; output: number; }
  Float: { input: number; output: number; }
  AccessmodFilesetMetadata: { input: any; output: any; }
  BigInt: { input: any; output: any; }
  Date: { input: any; output: any; }
  DateTime: { input: any; output: any; }
  Generic: { input: any; output: any; }
  JSON: { input: any; output: any; }
  MovingSpeeds: { input: any; output: any; }
  OpaqueID: { input: any; output: any; }
  SimplifiedExtentType: { input: any; output: any; }
  StackPriorities: { input: any; output: any; }
  TimeThresholds: { input: any; output: any; }
  URL: { input: any; output: any; }
  UUID: { input: any; output: any; }
};

export type AccessmodAccessRequest = {
  __typename?: 'AccessmodAccessRequest';
  acceptedTos: Scalars['Boolean']['output'];
  createdAt: Scalars['DateTime']['output'];
  email: Scalars['String']['output'];
  firstName: Scalars['String']['output'];
  id: Scalars['String']['output'];
  lastName: Scalars['String']['output'];
  status: AccessmodAccessRequestStatus;
  updatedAt: Scalars['DateTime']['output'];
};

export type AccessmodAccessRequestPage = {
  __typename?: 'AccessmodAccessRequestPage';
  items: Array<AccessmodAccessRequest>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

export enum AccessmodAccessRequestStatus {
  Approved = 'APPROVED',
  Denied = 'DENIED',
  Pending = 'PENDING'
}

export type AccessmodAccessibilityAnalysis = AccessmodAnalysis & AccessmodOwnership & {
  __typename?: 'AccessmodAccessibilityAnalysis';
  algorithm?: Maybe<AccessmodAccessibilityAnalysisAlgorithm>;
  author: User;
  barrier?: Maybe<AccessmodFileset>;
  createdAt: Scalars['DateTime']['output'];
  dem?: Maybe<AccessmodFileset>;
  frictionSurface?: Maybe<AccessmodFileset>;
  healthFacilities?: Maybe<AccessmodFileset>;
  id: Scalars['String']['output'];
  invertDirection?: Maybe<Scalars['Boolean']['output']>;
  knightMove?: Maybe<Scalars['Boolean']['output']>;
  landCover?: Maybe<AccessmodFileset>;
  maxTravelTime?: Maybe<Scalars['Int']['output']>;
  movingSpeeds?: Maybe<Scalars['MovingSpeeds']['output']>;
  name: Scalars['String']['output'];
  owner?: Maybe<AccessmodOwner>;
  permissions: AccessmodAnalysisPermissions;
  stack?: Maybe<AccessmodFileset>;
  stackPriorities?: Maybe<Scalars['StackPriorities']['output']>;
  status: AccessmodAnalysisStatus;
  transportNetwork?: Maybe<AccessmodFileset>;
  travelTimes?: Maybe<AccessmodFileset>;
  type: AccessmodAnalysisType;
  updatedAt: Scalars['DateTime']['output'];
  water?: Maybe<AccessmodFileset>;
  waterAllTouched?: Maybe<Scalars['Boolean']['output']>;
};

export enum AccessmodAccessibilityAnalysisAlgorithm {
  Anisotropic = 'ANISOTROPIC',
  Isotropic = 'ISOTROPIC'
}

export type AccessmodAnalysis = {
  author: User;
  createdAt: Scalars['DateTime']['output'];
  id: Scalars['String']['output'];
  name: Scalars['String']['output'];
  permissions: AccessmodAnalysisPermissions;
  status: AccessmodAnalysisStatus;
  type: AccessmodAnalysisType;
  updatedAt: Scalars['DateTime']['output'];
};

export type AccessmodAnalysisPage = {
  __typename?: 'AccessmodAnalysisPage';
  items: Array<AccessmodAnalysis>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

export type AccessmodAnalysisPermissions = {
  __typename?: 'AccessmodAnalysisPermissions';
  delete: Scalars['Boolean']['output'];
  run: Scalars['Boolean']['output'];
  update: Scalars['Boolean']['output'];
};

export enum AccessmodAnalysisStatus {
  Draft = 'DRAFT',
  Failed = 'FAILED',
  Queued = 'QUEUED',
  Ready = 'READY',
  Running = 'RUNNING',
  Success = 'SUCCESS'
}

export enum AccessmodAnalysisType {
  Accessibility = 'ACCESSIBILITY',
  GeographicCoverage = 'GEOGRAPHIC_COVERAGE',
  ZonalStatistics = 'ZONAL_STATISTICS'
}

export type AccessmodFile = {
  __typename?: 'AccessmodFile';
  createdAt: Scalars['DateTime']['output'];
  fileset?: Maybe<AccessmodFileset>;
  id: Scalars['String']['output'];
  mimeType: Scalars['String']['output'];
  name: Scalars['String']['output'];
  updatedAt: Scalars['DateTime']['output'];
  uri: Scalars['String']['output'];
};

export type AccessmodFileset = AccessmodOwnership & {
  __typename?: 'AccessmodFileset';
  author: User;
  createdAt: Scalars['DateTime']['output'];
  files: Array<AccessmodFile>;
  id: Scalars['String']['output'];
  metadata: Scalars['AccessmodFilesetMetadata']['output'];
  mode: AccessmodFilesetMode;
  name: Scalars['String']['output'];
  owner?: Maybe<AccessmodOwner>;
  permissions: AccessmodFilesetPermissions;
  role: AccessmodFilesetRole;
  status: AccessmodFilesetStatus;
  updatedAt: Scalars['DateTime']['output'];
};

export enum AccessmodFilesetFormat {
  Raster = 'RASTER',
  Tabular = 'TABULAR',
  Vector = 'VECTOR'
}

export enum AccessmodFilesetMode {
  AutomaticAcquisition = 'AUTOMATIC_ACQUISITION',
  UserInput = 'USER_INPUT'
}

export type AccessmodFilesetPage = {
  __typename?: 'AccessmodFilesetPage';
  items: Array<AccessmodFileset>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

export type AccessmodFilesetPermissions = {
  __typename?: 'AccessmodFilesetPermissions';
  createFile: Scalars['Boolean']['output'];
  delete: Scalars['Boolean']['output'];
  update: Scalars['Boolean']['output'];
};

export type AccessmodFilesetRole = {
  __typename?: 'AccessmodFilesetRole';
  code: AccessmodFilesetRoleCode;
  createdAt: Scalars['DateTime']['output'];
  format: AccessmodFilesetFormat;
  id: Scalars['String']['output'];
  name: Scalars['String']['output'];
  updatedAt: Scalars['DateTime']['output'];
};

export enum AccessmodFilesetRoleCode {
  Barrier = 'BARRIER',
  Boundaries = 'BOUNDARIES',
  Coverage = 'COVERAGE',
  Dem = 'DEM',
  FrictionSurface = 'FRICTION_SURFACE',
  Geometry = 'GEOMETRY',
  HealthFacilities = 'HEALTH_FACILITIES',
  LandCover = 'LAND_COVER',
  Population = 'POPULATION',
  Stack = 'STACK',
  TransportNetwork = 'TRANSPORT_NETWORK',
  TravelTimes = 'TRAVEL_TIMES',
  Water = 'WATER',
  ZonalStatistics = 'ZONAL_STATISTICS',
  ZonalStatisticsTable = 'ZONAL_STATISTICS_TABLE'
}

export enum AccessmodFilesetStatus {
  Invalid = 'INVALID',
  Pending = 'PENDING',
  ToAcquire = 'TO_ACQUIRE',
  Valid = 'VALID',
  Validating = 'VALIDATING'
}

export type AccessmodGeographicCoverageAnalysis = AccessmodAnalysis & AccessmodOwnership & {
  __typename?: 'AccessmodGeographicCoverageAnalysis';
  anisotropic?: Maybe<Scalars['Boolean']['output']>;
  author: User;
  catchmentAreas?: Maybe<AccessmodFileset>;
  createdAt: Scalars['DateTime']['output'];
  dem?: Maybe<AccessmodFileset>;
  frictionSurface?: Maybe<AccessmodFileset>;
  geographicCoverage?: Maybe<AccessmodFileset>;
  healthFacilities?: Maybe<AccessmodFileset>;
  hfProcessingOrder?: Maybe<Scalars['String']['output']>;
  id: Scalars['String']['output'];
  maxTravelTime?: Maybe<Scalars['Int']['output']>;
  name: Scalars['String']['output'];
  owner?: Maybe<AccessmodOwner>;
  permissions: AccessmodAnalysisPermissions;
  population?: Maybe<AccessmodFileset>;
  status: AccessmodAnalysisStatus;
  type: AccessmodAnalysisType;
  updatedAt: Scalars['DateTime']['output'];
};

export type AccessmodOwner = Team | User;

export type AccessmodOwnership = {
  owner?: Maybe<AccessmodOwner>;
};

export type AccessmodProject = AccessmodOwnership & {
  __typename?: 'AccessmodProject';
  author: User;
  country: Country;
  createdAt: Scalars['DateTime']['output'];
  crs: Scalars['Int']['output'];
  dem?: Maybe<AccessmodFileset>;
  description: Scalars['String']['output'];
  extent?: Maybe<Array<Array<Scalars['Float']['output']>>>;
  id: Scalars['String']['output'];
  members: Array<AccessmodProjectMember>;
  name: Scalars['String']['output'];
  owner?: Maybe<AccessmodOwner>;
  permissions: AccessmodProjectPermissions;
  spatialResolution: Scalars['Int']['output'];
  updatedAt: Scalars['DateTime']['output'];
};

export type AccessmodProjectMember = {
  __typename?: 'AccessmodProjectMember';
  createdAt: Scalars['DateTime']['output'];
  id: Scalars['String']['output'];
  mode: PermissionMode;
  permissions: AccessmodProjectMemberPermissions;
  project: AccessmodProject;
  team?: Maybe<Team>;
  updatedAt: Scalars['DateTime']['output'];
  user?: Maybe<User>;
};

export type AccessmodProjectMemberPermissions = {
  __typename?: 'AccessmodProjectMemberPermissions';
  delete: Scalars['Boolean']['output'];
  update: Scalars['Boolean']['output'];
};

export enum AccessmodProjectOrder {
  NameAsc = 'NAME_ASC',
  NameDesc = 'NAME_DESC',
  UpdatedAtAsc = 'UPDATED_AT_ASC',
  UpdatedAtDesc = 'UPDATED_AT_DESC'
}

export type AccessmodProjectPage = {
  __typename?: 'AccessmodProjectPage';
  items: Array<AccessmodProject>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

export type AccessmodProjectPermissions = {
  __typename?: 'AccessmodProjectPermissions';
  createAnalysis: Scalars['Boolean']['output'];
  createFileset: Scalars['Boolean']['output'];
  createMember: Scalars['Boolean']['output'];
  createPermission: Scalars['Boolean']['output'];
  delete: Scalars['Boolean']['output'];
  update: Scalars['Boolean']['output'];
};

export type AccessmodZonalStatistics = AccessmodAnalysis & AccessmodOwnership & {
  __typename?: 'AccessmodZonalStatistics';
  author: User;
  boundaries?: Maybe<AccessmodFileset>;
  createdAt: Scalars['DateTime']['output'];
  id: Scalars['String']['output'];
  name: Scalars['String']['output'];
  owner?: Maybe<AccessmodOwner>;
  permissions: AccessmodAnalysisPermissions;
  population?: Maybe<AccessmodFileset>;
  status: AccessmodAnalysisStatus;
  timeThresholds?: Maybe<Scalars['TimeThresholds']['output']>;
  travelTimes?: Maybe<AccessmodFileset>;
  type: AccessmodAnalysisType;
  updatedAt: Scalars['DateTime']['output'];
  zonalStatisticsGeo?: Maybe<AccessmodFileset>;
  zonalStatisticsTable?: Maybe<AccessmodFileset>;
};

/** The AddOrganizationMemberError enum represents the possible errors that can occur during the addOrganizationMember mutation. */
export enum AddOrganizationMemberError {
  /** Indicates that the user does not have permission to add members to the organization. */
  PermissionDenied = 'PERMISSION_DENIED'
}

/** The AddOrganizationMemberInput type represents the input for the addOrganizationMember mutation. */
export type AddOrganizationMemberInput = {
  /** The unique identifier of the organization. */
  organizationId: Scalars['UUID']['input'];
  /** The role of the user in the organization. */
  role: OrganizationMembershipRole;
  /** The email address of the user to add to the organization. */
  userEmail: Scalars['String']['input'];
};

/** The AddOrganizationMemberResult type represents the result of the addOrganizationMember mutation. */
export type AddOrganizationMemberResult = {
  __typename?: 'AddOrganizationMemberResult';
  /** The list of errors that occurred during the addOrganizationMember mutation. */
  errors: Array<AddOrganizationMemberError>;
  /** The created organization membership object. */
  membership?: Maybe<OrganizationMembership>;
  /** Indicates whether the addOrganizationMember mutation was successful. */
  success: Scalars['Boolean']['output'];
};

/** Represents the input for adding an output to a pipeline. */
export type AddPipelineOutputInput = {
  name?: InputMaybe<Scalars['String']['input']>;
  type: Scalars['String']['input'];
  uri: Scalars['String']['input'];
};

/** Represents the result of adding an output to a pipeline. */
export type AddPipelineOutputResult = {
  __typename?: 'AddPipelineOutputResult';
  errors: Array<PipelineError>;
  success: Scalars['Boolean']['output'];
};

export type AddPipelineRecipientResult = {
  __typename?: 'AddPipelineRecipientResult';
  errors: Array<PipelineRecipientError>;
  recipient?: Maybe<PipelineRecipient>;
  success: Scalars['Boolean']['output'];
};

/** Represents the error message for adding a web app to favorites. */
export enum AddToFavoritesError {
  WebappNotFound = 'WEBAPP_NOT_FOUND'
}

/** Represents the input for adding a web app to favorites. */
export type AddToFavoritesInput = {
  webappId: Scalars['ID']['input'];
};

/** Represents the result of adding a web app to favorites. */
export type AddToFavoritesResult = {
  __typename?: 'AddToFavoritesResult';
  errors: Array<AddToFavoritesError>;
  success: Scalars['Boolean']['output'];
};

/** Represents the error message for adding a webapp to shortcuts. */
export enum AddWebappToShortcutsError {
  ItemAlreadyExists = 'ITEM_ALREADY_EXISTS',
  ItemNotFound = 'ITEM_NOT_FOUND'
}

/** Represents the input for adding a webapp to shortcuts. */
export type AddWebappToShortcutsInput = {
  webappId: Scalars['UUID']['input'];
};

/** Represents the result of adding a webapp to shortcuts. */
export type AddWebappToShortcutsResult = {
  __typename?: 'AddWebappToShortcutsResult';
  errors: Array<AddWebappToShortcutsError>;
  success: Scalars['Boolean']['output'];
};

export type AiLabel = {
  __typename?: 'AiLabel';
  label: Scalars['String']['output'];
  value: Scalars['String']['output'];
};

export type AiLabels = {
  __typename?: 'AiLabels';
  models: Array<AiLabel>;
  providers: Array<AiLabel>;
};

/** Represents the available AI models. */
export enum AiModel {
  Haiku = 'haiku',
  Opus = 'opus',
  Sonnet = 'sonnet'
}

/** Represents the available AI providers. */
export enum AiProvider {
  Anthropic = 'anthropic',
  Managed = 'managed'
}

export type AiSettings = {
  __typename?: 'AiSettings';
  enabled?: Maybe<Scalars['Boolean']['output']>;
  hasApiKey?: Maybe<Scalars['Boolean']['output']>;
  model?: Maybe<AiModel>;
  provider?: Maybe<AiProvider>;
};

export enum ApproveAccessmodAccessRequestError {
  Invalid = 'INVALID'
}

export type ApproveAccessmodAccessRequestInput = {
  id: Scalars['String']['input'];
};

export type ApproveAccessmodAccessRequestResult = {
  __typename?: 'ApproveAccessmodAccessRequestResult';
  errors: Array<ApproveAccessmodAccessRequestError>;
  success: Scalars['Boolean']['output'];
};

/** Enum representing the possible errors that can occur when archiving a workspace. */
export enum ArchiveWorkspaceError {
  NotFound = 'NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

/** Represents the input for archiving a workspace. */
export type ArchiveWorkspaceInput = {
  slug: Scalars['String']['input'];
};

/** Represents the result of archiving a workspace. */
export type ArchiveWorkspaceResult = {
  __typename?: 'ArchiveWorkspaceResult';
  errors: Array<ArchiveWorkspaceError>;
  success: Scalars['Boolean']['output'];
};

export type AssistantConversation = {
  __typename?: 'AssistantConversation';
  createdAt: Scalars['DateTime']['output'];
  id: Scalars['UUID']['output'];
  messages: AssistantMessagePage;
  name?: Maybe<Scalars['String']['output']>;
  totalInputTokens: Scalars['Int']['output'];
  totalOutputTokens: Scalars['Int']['output'];
  updatedAt: Scalars['DateTime']['output'];
};


export type AssistantConversationMessagesArgs = {
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
};

export type AssistantMessage = {
  __typename?: 'AssistantMessage';
  content: Array<AssistantMessageSegment>;
  createdAt: Scalars['DateTime']['output'];
  id: Scalars['UUID']['output'];
  inputTokens?: Maybe<Scalars['Int']['output']>;
  outputTokens?: Maybe<Scalars['Int']['output']>;
  role: Scalars['String']['output'];
};

export type AssistantMessagePage = {
  __typename?: 'AssistantMessagePage';
  items: Array<AssistantMessage>;
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

export type AssistantMessageSegment = AssistantTextSegment | AssistantToolSegment;

export type AssistantTextSegment = {
  __typename?: 'AssistantTextSegment';
  content: Scalars['String']['output'];
};

/**
 * The set of tool names any agent can call, and thus any name that can appear in
 * `AssistantToolSegment.toolName`. Declared here so GraphQL codegen emits a typed
 * enum the assistant frontend keys off for rendering. Keep in sync with the agent
 * registry (`hexa.assistant.agents.all_agent_tool_names`) — a unit test enforces this.
 */
export enum AssistantToolName {
  CreatePipeline = 'create_pipeline',
  CreateSavedQuery = 'create_saved_query',
  CreateStaticWebapp = 'create_static_webapp',
  GetDataset = 'get_dataset',
  GetDbSchema = 'get_db_schema',
  GetDbTableSchema = 'get_db_table_schema',
  GetHelpOrDoc = 'get_help_or_doc',
  GetPipeline = 'get_pipeline',
  GetPipelineRun = 'get_pipeline_run',
  GetSavedQuery = 'get_saved_query',
  GetWorkspace = 'get_workspace',
  GlobFiles = 'glob_files',
  GlobWebappFiles = 'glob_webapp_files',
  GrepWebappFiles = 'grep_webapp_files',
  ListConnections = 'list_connections',
  ListDatasets = 'list_datasets',
  ListFiles = 'list_files',
  ListPipelines = 'list_pipelines',
  ListSavedQueries = 'list_saved_queries',
  PreviewDatasetFile = 'preview_dataset_file',
  ProposePipelineVersion = 'propose_pipeline_version',
  ProposeWebappVersion = 'propose_webapp_version',
  ReadFile = 'read_file',
  ReadWebappFile = 'read_webapp_file',
  UpdateSavedQuery = 'update_saved_query'
}

export type AssistantToolSegment = {
  __typename?: 'AssistantToolSegment';
  id?: Maybe<Scalars['UUID']['output']>;
  proposalPending: Scalars['Boolean']['output'];
  success: Scalars['Boolean']['output'];
  /**
   * Typed view of `toolName`, resolved against the current tool roster. The primary
   * handle for tool-identity logic in the UI. Null when the stored name is not a
   * known tool (an old conversation that used a since-removed tool, or no name),
   * so historical data degrades gracefully instead of breaking enum serialization.
   */
  tool?: Maybe<AssistantToolName>;
  toolCallId: Scalars['String']['output'];
  toolInput: Scalars['JSON']['output'];
  /**
   * Raw persisted tool name, always present — used for display and shared with the
   * live SSE stream, which carries the name as a plain string.
   */
  toolName: Scalars['String']['output'];
  toolOutput?: Maybe<Scalars['JSON']['output']>;
};

export enum AuthorizeMcpConnectionError {
  ClientNotFound = 'CLIENT_NOT_FOUND',
  OrganizationNotFound = 'ORGANIZATION_NOT_FOUND',
  ToolNotFound = 'TOOL_NOT_FOUND',
  WorkspaceAiDisabled = 'WORKSPACE_AI_DISABLED',
  WorkspaceNotFound = 'WORKSPACE_NOT_FOUND'
}

/**
 * The grant a user picks on the consent screen, before the client holds a token.
 * Creates the connection if this is the client's first authorization.
 */
export type AuthorizeMcpConnectionInput = {
  clientId: Scalars['String']['input'];
  organizationIds?: InputMaybe<Array<Scalars['UUID']['input']>>;
  tools?: InputMaybe<Array<Scalars['String']['input']>>;
  workspaceSlugs?: InputMaybe<Array<Scalars['String']['input']>>;
};

export type AuthorizeMcpConnectionResult = {
  __typename?: 'AuthorizeMCPConnectionResult';
  errors: Array<AuthorizeMcpConnectionError>;
  mcpConnection?: Maybe<McpConnection>;
  success: Scalars['Boolean']['output'];
};

/** The Avatar type represents the avatar of a user. */
export type Avatar = {
  __typename?: 'Avatar';
  /** The color of the user's avatar. */
  color: Scalars['String']['output'];
  /** The initials of the user's avatar. */
  initials: Scalars['String']['output'];
};

/** A bucket is where all the files and data related to a workspace are stored. */
export type Bucket = {
  __typename?: 'Bucket';
  name: Scalars['String']['output'];
  object?: Maybe<BucketObject>;
  objects: BucketObjectPage;
};


/** A bucket is where all the files and data related to a workspace are stored. */
export type BucketObjectArgs = {
  key: Scalars['String']['input'];
};


/** A bucket is where all the files and data related to a workspace are stored. */
export type BucketObjectsArgs = {
  ignoreHiddenFiles?: InputMaybe<Scalars['Boolean']['input']>;
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
  prefix?: InputMaybe<Scalars['String']['input']>;
  query?: InputMaybe<Scalars['String']['input']>;
};

/** An object in a workspace's bucket. */
export type BucketObject = {
  __typename?: 'BucketObject';
  key: Scalars['String']['output'];
  name: Scalars['String']['output'];
  path: Scalars['String']['output'];
  size?: Maybe<Scalars['BigInt']['output']>;
  type: BucketObjectType;
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
};

/** A page of objects in a workspace's bucket. */
export type BucketObjectPage = {
  __typename?: 'BucketObjectPage';
  hasNextPage: Scalars['Boolean']['output'];
  hasPreviousPage: Scalars['Boolean']['output'];
  items: Array<BucketObject>;
  pageNumber: Scalars['Int']['output'];
};

/** The type of an object in a workspace's bucket. */
export enum BucketObjectType {
  Directory = 'DIRECTORY',
  File = 'FILE'
}

export type Config = {
  __typename?: 'Config';
  /** Whether self-registration is enabled. */
  allowSelfRegistration: Scalars['Boolean']['output'];
  /** Whether this instance's AI assistant is managed (hosted) by us. When true, organizations can only enable/disable the assistant; when false they configure their own provider, model and API key. */
  assistantManaged: Scalars['Boolean']['output'];
  /** Configured external OIDC login providers. Empty when none are enabled. */
  oidcProviders: Array<OidcProvider>;
  /** Whether username/password login is enabled. False when OIDC providers are configured. */
  passwordLoginEnabled: Scalars['Boolean']['output'];
  /** List of requirements for the password. */
  passwordRequirements?: Maybe<Array<Scalars['String']['output']>>;
};

/** Represents a connection to an external data source or service. */
export type Connection = {
  createdAt: Scalars['DateTime']['output'];
  description?: Maybe<Scalars['String']['output']>;
  fields: Array<ConnectionField>;
  id: Scalars['String']['output'];
  name: Scalars['String']['output'];
  permissions: ConnectionPermissions;
  slug: Scalars['String']['output'];
  type: ConnectionType;
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  user?: Maybe<User>;
};

/** Represents a field in a connection. */
export type ConnectionField = {
  __typename?: 'ConnectionField';
  code: Scalars['String']['output'];
  createdAt: Scalars['DateTime']['output'];
  secret: Scalars['Boolean']['output'];
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  value?: Maybe<Scalars['String']['output']>;
};

/** Represents the input for a connection field. */
export type ConnectionFieldInput = {
  code: Scalars['String']['input'];
  secret: Scalars['Boolean']['input'];
  value?: InputMaybe<Scalars['String']['input']>;
};

/** Represents the permissions of a connection. */
export type ConnectionPermissions = {
  __typename?: 'ConnectionPermissions';
  delete: Scalars['Boolean']['output'];
  update: Scalars['Boolean']['output'];
};

/** How web apps can call the API of a custom connection without seeing its secret. */
export type ConnectionProxy = {
  __typename?: 'ConnectionProxy';
  authScheme: ConnectionProxyAuthScheme;
  headerName?: Maybe<Scalars['String']['output']>;
  readOnly: Scalars['Boolean']['output'];
  secretField: Scalars['String']['output'];
  urlField: Scalars['String']['output'];
  usernameField?: Maybe<Scalars['String']['output']>;
};

export enum ConnectionProxyAuthScheme {
  Basic = 'BASIC',
  Bearer = 'BEARER',
  Header = 'HEADER'
}

export type ConnectionProxyInput = {
  authScheme: ConnectionProxyAuthScheme;
  headerName?: InputMaybe<Scalars['String']['input']>;
  readOnly?: InputMaybe<Scalars['Boolean']['input']>;
  secretField: Scalars['String']['input'];
  urlField: Scalars['String']['input'];
  usernameField?: InputMaybe<Scalars['String']['input']>;
};

/** Represents the types of connections. */
export enum ConnectionType {
  Custom = 'CUSTOM',
  Dhis2 = 'DHIS2',
  Gcs = 'GCS',
  Iaso = 'IASO',
  Postgresql = 'POSTGRESQL',
  S3 = 'S3'
}

/** The ConvertExternalCollaboratorToMemberError enum represents the possible errors that can occur during the convertExternalCollaboratorToMember mutation. */
export enum ConvertExternalCollaboratorToMemberError {
  /** Indicates that the user is not an external collaborator (either not in any workspace or already an org member). */
  NotExternalCollaborator = 'NOT_EXTERNAL_COLLABORATOR',
  /** Indicates that the organization was not found. */
  OrganizationNotFound = 'ORGANIZATION_NOT_FOUND',
  /** Indicates that the user does not have permission to convert external collaborators. */
  PermissionDenied = 'PERMISSION_DENIED',
  /** Indicates that the organization has reached its user limit (SaaS only). */
  UsersLimitReached = 'USERS_LIMIT_REACHED',
  /** Indicates that the user was not found. */
  UserNotFound = 'USER_NOT_FOUND'
}

/** The ConvertExternalCollaboratorToMemberInput type represents the input for the convertExternalCollaboratorToMember mutation. */
export type ConvertExternalCollaboratorToMemberInput = {
  /** The unique identifier of the organization. */
  organizationId: Scalars['UUID']['input'];
  /** The role to assign to the new organization member. */
  role: OrganizationMembershipRole;
  /** The unique identifier of the user to convert to organization member. */
  userId: Scalars['UUID']['input'];
};

/** The ConvertExternalCollaboratorToMemberResult type represents the result of the convertExternalCollaboratorToMember mutation. */
export type ConvertExternalCollaboratorToMemberResult = {
  __typename?: 'ConvertExternalCollaboratorToMemberResult';
  /** The list of errors that occurred during the convertExternalCollaboratorToMember mutation. */
  errors: Array<ConvertExternalCollaboratorToMemberError>;
  /** The created organization membership object. */
  membership?: Maybe<OrganizationMembership>;
  /** Indicates whether the convertExternalCollaboratorToMember mutation was successful. */
  success: Scalars['Boolean']['output'];
};

export type Country = {
  __typename?: 'Country';
  alpha3: Scalars['String']['output'];
  code: Scalars['String']['output'];
  flag: Scalars['String']['output'];
  name: Scalars['String']['output'];
  whoInfo: WhoInfo;
};

export type CountryInput = {
  alpha3?: InputMaybe<Scalars['String']['input']>;
  code: Scalars['String']['input'];
  flag?: InputMaybe<Scalars['String']['input']>;
  name?: InputMaybe<Scalars['String']['input']>;
};

export enum CreateAccessmodAccessibilityAnalysisError {
  NameDuplicate = 'NAME_DUPLICATE'
}

export type CreateAccessmodAccessibilityAnalysisInput = {
  name: Scalars['String']['input'];
  projectId: Scalars['String']['input'];
};

export type CreateAccessmodAccessibilityAnalysisResult = {
  __typename?: 'CreateAccessmodAccessibilityAnalysisResult';
  analysis?: Maybe<AccessmodAccessibilityAnalysis>;
  errors: Array<CreateAccessmodAccessibilityAnalysisError>;
  success: Scalars['Boolean']['output'];
};

export enum CreateAccessmodFileError {
  InvalidUri = 'INVALID_URI',
  TooManyUploads = 'TOO_MANY_UPLOADS',
  UriDuplicate = 'URI_DUPLICATE'
}

export type CreateAccessmodFileInput = {
  filesetId: Scalars['String']['input'];
  mimeType: Scalars['String']['input'];
  uri: Scalars['String']['input'];
};

export type CreateAccessmodFileResult = {
  __typename?: 'CreateAccessmodFileResult';
  errors: Array<CreateAccessmodFileError>;
  file?: Maybe<AccessmodFile>;
  success: Scalars['Boolean']['output'];
};

export enum CreateAccessmodFilesetError {
  NameDuplicate = 'NAME_DUPLICATE',
  PermissionDenied = 'PERMISSION_DENIED'
}

export type CreateAccessmodFilesetInput = {
  automatic?: InputMaybe<Scalars['Boolean']['input']>;
  metadata?: InputMaybe<Scalars['AccessmodFilesetMetadata']['input']>;
  name: Scalars['String']['input'];
  projectId: Scalars['String']['input'];
  roleId: Scalars['String']['input'];
};

export type CreateAccessmodFilesetResult = {
  __typename?: 'CreateAccessmodFilesetResult';
  errors: Array<CreateAccessmodFilesetError>;
  fileset?: Maybe<AccessmodFileset>;
  success: Scalars['Boolean']['output'];
};

export enum CreateAccessmodProjectError {
  NameDuplicate = 'NAME_DUPLICATE',
  PermissionDenied = 'PERMISSION_DENIED'
}

export type CreateAccessmodProjectInput = {
  country: CountryInput;
  crs: Scalars['Int']['input'];
  description?: InputMaybe<Scalars['String']['input']>;
  extent?: InputMaybe<Array<Array<Scalars['Float']['input']>>>;
  name: Scalars['String']['input'];
  spatialResolution: Scalars['Int']['input'];
};

export enum CreateAccessmodProjectMemberError {
  AlreadyExists = 'ALREADY_EXISTS',
  NotFound = 'NOT_FOUND',
  NotImplemented = 'NOT_IMPLEMENTED',
  PermissionDenied = 'PERMISSION_DENIED'
}

export type CreateAccessmodProjectMemberInput = {
  mode: PermissionMode;
  projectId: Scalars['String']['input'];
  teamId?: InputMaybe<Scalars['String']['input']>;
  userId?: InputMaybe<Scalars['String']['input']>;
};

export type CreateAccessmodProjectMemberResult = {
  __typename?: 'CreateAccessmodProjectMemberResult';
  errors: Array<CreateAccessmodProjectMemberError>;
  member?: Maybe<AccessmodProjectMember>;
  success: Scalars['Boolean']['output'];
};

export type CreateAccessmodProjectResult = {
  __typename?: 'CreateAccessmodProjectResult';
  errors: Array<CreateAccessmodProjectError>;
  project?: Maybe<AccessmodProject>;
  success: Scalars['Boolean']['output'];
};

export enum CreateAccessmodZonalStatisticsError {
  NameDuplicate = 'NAME_DUPLICATE'
}

export type CreateAccessmodZonalStatisticsInput = {
  name: Scalars['String']['input'];
  projectId: Scalars['String']['input'];
};

export type CreateAccessmodZonalStatisticsResult = {
  __typename?: 'CreateAccessmodZonalStatisticsResult';
  analysis?: Maybe<AccessmodZonalStatistics>;
  errors: Array<CreateAccessmodZonalStatisticsError>;
  success: Scalars['Boolean']['output'];
};

export enum CreateAssistantConversationError {
  InvalidInstructionSet = 'INVALID_INSTRUCTION_SET',
  InvalidLinkedObjectType = 'INVALID_LINKED_OBJECT_TYPE',
  LinkedObjectNotFound = 'LINKED_OBJECT_NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED',
  WorkspaceNotFound = 'WORKSPACE_NOT_FOUND'
}

export type CreateAssistantConversationInput = {
  instructionSet?: InputMaybe<Scalars['String']['input']>;
  linkedObjectId?: InputMaybe<Scalars['UUID']['input']>;
  linkedObjectType?: InputMaybe<LinkedObjectType>;
  workspaceSlug: Scalars['String']['input'];
};

export type CreateAssistantConversationResult = {
  __typename?: 'CreateAssistantConversationResult';
  conversation?: Maybe<AssistantConversation>;
  errors: Array<CreateAssistantConversationError>;
  success: Scalars['Boolean']['output'];
};

/** Errors that can occur when creating a folder in a workspace's bucket. */
export enum CreateBucketFolderError {
  AlreadyExists = 'ALREADY_EXISTS',
  InvalidPath = 'INVALID_PATH',
  NotFound = 'NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

/** Input for creating a folder in a workspace's bucket. */
export type CreateBucketFolderInput = {
  folderKey: Scalars['String']['input'];
  workspaceSlug: Scalars['String']['input'];
};

/** The result of creating a folder in a workspace's bucket. */
export type CreateBucketFolderResult = {
  __typename?: 'CreateBucketFolderResult';
  errors: Array<CreateBucketFolderError>;
  folder?: Maybe<BucketObject>;
  success: Scalars['Boolean']['output'];
};

/** Represents the error types for creating a connection. */
export enum CreateConnectionError {
  InvalidProxy = 'INVALID_PROXY',
  InvalidSlug = 'INVALID_SLUG',
  PermissionDenied = 'PERMISSION_DENIED',
  WorkspaceNotFound = 'WORKSPACE_NOT_FOUND'
}

/** Represents the input for creating a connection. */
export type CreateConnectionInput = {
  description?: InputMaybe<Scalars['String']['input']>;
  fields?: InputMaybe<Array<ConnectionFieldInput>>;
  name: Scalars['String']['input'];
  proxy?: InputMaybe<ConnectionProxyInput>;
  slug?: InputMaybe<Scalars['String']['input']>;
  type: ConnectionType;
  workspaceSlug: Scalars['String']['input'];
};

/** Represents the result of creating a connection. */
export type CreateConnectionResult = {
  __typename?: 'CreateConnectionResult';
  connection?: Maybe<Connection>;
  errors: Array<CreateConnectionError>;
  success: Scalars['Boolean']['output'];
};

/** Errors that can occur when creating a dataset. */
export enum CreateDatasetError {
  FileUploadFailed = 'FILE_UPLOAD_FAILED',
  PermissionDenied = 'PERMISSION_DENIED',
  WorkspaceNotFound = 'WORKSPACE_NOT_FOUND'
}

/** Input for creating a dataset. */
export type CreateDatasetInput = {
  description?: InputMaybe<Scalars['String']['input']>;
  files?: InputMaybe<Array<DatasetVersionFileContentInput>>;
  name: Scalars['String']['input'];
  workspaceSlug: Scalars['String']['input'];
};

/** Result of creating a dataset. */
export type CreateDatasetResult = {
  __typename?: 'CreateDatasetResult';
  dataset?: Maybe<Dataset>;
  errors: Array<CreateDatasetError>;
  link?: Maybe<DatasetLink>;
  success: Scalars['Boolean']['output'];
};

/** Errors that can occur when creating a dataset version. */
export enum CreateDatasetVersionError {
  DatasetNotFound = 'DATASET_NOT_FOUND',
  DuplicateName = 'DUPLICATE_NAME',
  FileUploadFailed = 'FILE_UPLOAD_FAILED',
  PermissionDenied = 'PERMISSION_DENIED'
}

/** Errors that can occur when creating a dataset version file. */
export enum CreateDatasetVersionFileError {
  AlreadyExists = 'ALREADY_EXISTS',
  InvalidUri = 'INVALID_URI',
  LockedVersion = 'LOCKED_VERSION',
  PermissionDenied = 'PERMISSION_DENIED',
  VersionNotFound = 'VERSION_NOT_FOUND'
}

/** Input for creating a dataset version file. */
export type CreateDatasetVersionFileInput = {
  contentType: Scalars['String']['input'];
  uri: Scalars['String']['input'];
  versionId: Scalars['ID']['input'];
};

/** Result of creating a dataset version file. */
export type CreateDatasetVersionFileResult = {
  __typename?: 'CreateDatasetVersionFileResult';
  errors: Array<CreateDatasetVersionFileError>;
  /** The created file object */
  file?: Maybe<DatasetVersionFile>;
  success: Scalars['Boolean']['output'];
  /**
   * The URL to upload the file to
   * @deprecated moved to dedicated generateDatasetUploadUrl mutation
   */
  uploadUrl: Scalars['String']['output'];
};

/** Input for creating a dataset version. */
export type CreateDatasetVersionInput = {
  changelog?: InputMaybe<Scalars['String']['input']>;
  datasetId: Scalars['ID']['input'];
  files?: InputMaybe<Array<DatasetVersionFileContentInput>>;
  name: Scalars['String']['input'];
};

/** Result of creating a dataset version. */
export type CreateDatasetVersionResult = {
  __typename?: 'CreateDatasetVersionResult';
  errors: Array<CreateDatasetVersionError>;
  success: Scalars['Boolean']['output'];
  version?: Maybe<DatasetVersion>;
};

/** The CreateMembershipError enum represents the possible errors that can occur during the createMembership mutation. */
export enum CreateMembershipError {
  /** Indicates that a membership with the same user and team already exists. */
  AlreadyExists = 'ALREADY_EXISTS',
  /** Indicates that the team or user was not found. */
  NotFound = 'NOT_FOUND',
  /** Indicates that the user does not have permission to create a membership in the team. */
  PermissionDenied = 'PERMISSION_DENIED'
}

/** The CreateMembershipInput type represents the input for the createMembership mutation. */
export type CreateMembershipInput = {
  /** The role of the user in the team. */
  role: MembershipRole;
  /** The unique identifier of the team. */
  teamId: Scalars['UUID']['input'];
  /** The email address of the user to add to the team. */
  userEmail: Scalars['String']['input'];
};

/** The CreateMembershipResult type represents the result of the createMembership mutation. */
export type CreateMembershipResult = {
  __typename?: 'CreateMembershipResult';
  /** The list of errors that occurred during the createMembership mutation. */
  errors: Array<CreateMembershipError>;
  /** The created membership object. */
  membership?: Maybe<Membership>;
  /** Indicates whether the createMembership mutation was successful. */
  success: Scalars['Boolean']['output'];
};

/** The CreateOrganizationError enum represents the possible errors that can occur during the createOrganization mutation. */
export enum CreateOrganizationError {
  /** Indicates that the provided email is invalid or that its domain is not allowed. */
  InvalidEmail = 'INVALID_EMAIL',
  /** Indicates that neither or both of owner and ownerEmail were given. */
  InvalidOwner = 'INVALID_OWNER',
  /** Indicates that the provided short name is invalid (must be max 5 uppercase letters). */
  InvalidShortName = 'INVALID_SHORT_NAME',
  /** Indicates that an organization with the same name already exists. */
  NameDuplicate = 'NAME_DUPLICATE',
  /** Indicates that the user does not have permission to create an organization. */
  PermissionDenied = 'PERMISSION_DENIED'
}

/**
 * The CreateOrganizationInput type represents the input for the createOrganization mutation.
 * Used by the Bluesquare Console to provision new organizations after Stripe payment.
 */
export type CreateOrganizationInput = {
  /** The resource limits for the organization. */
  limits: ResourceCountsInput;
  /** The name of the organization. */
  name: Scalars['String']['input'];
  /** The organization owner. Exactly one of owner and ownerEmail must be given. */
  owner?: InputMaybe<OrganizationOwnerInput>;
  /**
   * The email address of the organization owner.
   * @deprecated Use `owner.email`.
   */
  ownerEmail?: InputMaybe<Scalars['String']['input']>;
  /** The subscription plan code (e.g., "openhexa_starter"). */
  planCode: Scalars['String']['input'];
  /**
   * Whether to email the owner (invitation link for a new user, notification for an existing one).
   * Defaults to true. The caller can pass false and send the owner to invitationUrl itself.
   */
  sendInvitationEmail?: InputMaybe<Scalars['Boolean']['input']>;
  /**
   * The short name of the organization (max 5 uppercase letters).
   * If not provided, it will be auto-generated from the name.
   */
  shortName?: InputMaybe<Scalars['String']['input']>;
  /** The date when the subscription ends. */
  subscriptionEndDate: Scalars['Date']['input'];
  /** The external subscription ID from the Bluesquare Console. */
  subscriptionId: Scalars['UUID']['input'];
  /** The date when the subscription starts. */
  subscriptionStartDate: Scalars['Date']['input'];
};

/** The CreateOrganizationResult type represents the result of the createOrganization mutation. */
export type CreateOrganizationResult = {
  __typename?: 'CreateOrganizationResult';
  /** The list of errors that occurred during the createOrganization mutation. */
  errors: Array<CreateOrganizationError>;
  /** The registration link for a new owner (null when the owner already had an account). Valid for 48 hours. */
  invitationUrl?: Maybe<Scalars['String']['output']>;
  /** A single-use link that logs in the owner created from owner.passwordHash and opens the organization. Valid for 15 minutes. */
  loginUrl?: Maybe<Scalars['String']['output']>;
  /** The created organization object. */
  organization?: Maybe<Organization>;
  /** Indicates whether the createOrganization mutation was successful. */
  success: Scalars['Boolean']['output'];
  /** The owner user object (created or existing). */
  user?: Maybe<User>;
};

/** Enum representing the possible errors that can occur when creating a pipeline from a template version. */
export enum CreatePipelineFromTemplateVersionError {
  PermissionDenied = 'PERMISSION_DENIED',
  PipelineTemplateVersionNotFound = 'PIPELINE_TEMPLATE_VERSION_NOT_FOUND',
  WorkspaceNotFound = 'WORKSPACE_NOT_FOUND'
}

/** Represents the input for creating a new pipeline from a template version. */
export type CreatePipelineFromTemplateVersionInput = {
  pipelineTemplateVersionId: Scalars['UUID']['input'];
  workspaceSlug: Scalars['String']['input'];
};

/** Represents the result of creating a new pipeline from a template version. */
export type CreatePipelineFromTemplateVersionResult = {
  __typename?: 'CreatePipelineFromTemplateVersionResult';
  errors?: Maybe<Array<CreatePipelineFromTemplateVersionError>>;
  pipeline?: Maybe<Pipeline>;
  success: Scalars['Boolean']['output'];
};

/** Represents the input for creating a pipeline. */
export type CreatePipelineInput = {
  /** @deprecated The code will be autogenerated */
  code?: InputMaybe<Scalars['String']['input']>;
  description?: InputMaybe<Scalars['String']['input']>;
  functionalType?: InputMaybe<PipelineFunctionalType>;
  name: Scalars['String']['input'];
  notebookPath?: InputMaybe<Scalars['String']['input']>;
  tags?: InputMaybe<Array<Scalars['String']['input']>>;
  version?: InputMaybe<CreatePipelineVersionInput>;
  workspaceSlug: Scalars['String']['input'];
};

/** Represents the input for adding a recipient to a pipeline. */
export type CreatePipelineRecipientInput = {
  notificationLevel: PipelineNotificationLevel;
  pipelineId: Scalars['UUID']['input'];
  userId: Scalars['UUID']['input'];
};

/** Represents the result of creating a pipeline. */
export type CreatePipelineResult = {
  __typename?: 'CreatePipelineResult';
  details?: Maybe<Scalars['String']['output']>;
  errors: Array<PipelineError>;
  pipeline?: Maybe<Pipeline>;
  pipelineVersion?: Maybe<PipelineVersion>;
  success: Scalars['Boolean']['output'];
};

/** Enum representing the possible errors that can occur when creating a pipeline template version. */
export enum CreatePipelineTemplateVersionError {
  DuplicateTemplateNameOrCode = 'DUPLICATE_TEMPLATE_NAME_OR_CODE',
  PermissionDenied = 'PERMISSION_DENIED',
  PipelineNotFound = 'PIPELINE_NOT_FOUND',
  PipelineVersionNotFound = 'PIPELINE_VERSION_NOT_FOUND',
  UnknownError = 'UNKNOWN_ERROR',
  WorkspaceNotFound = 'WORKSPACE_NOT_FOUND'
}

/** Represents the input for creating a new pipeline template version. */
export type CreatePipelineTemplateVersionInput = {
  changelog?: InputMaybe<Scalars['String']['input']>;
  code?: InputMaybe<Scalars['String']['input']>;
  config?: InputMaybe<Scalars['String']['input']>;
  description?: InputMaybe<Scalars['String']['input']>;
  documentation?: InputMaybe<Scalars['String']['input']>;
  extractDocumentationFromReadme?: InputMaybe<Scalars['Boolean']['input']>;
  name?: InputMaybe<Scalars['String']['input']>;
  pipelineId: Scalars['UUID']['input'];
  pipelineVersionId: Scalars['UUID']['input'];
  versionName?: InputMaybe<Scalars['String']['input']>;
  workspaceSlug: Scalars['String']['input'];
};

/** Represents the result of creating a new pipeline template version. */
export type CreatePipelineTemplateVersionResult = {
  __typename?: 'CreatePipelineTemplateVersionResult';
  errors?: Maybe<Array<CreatePipelineTemplateVersionError>>;
  pipelineTemplate?: Maybe<PipelineTemplate>;
  success: Scalars['Boolean']['output'];
};

/**
 * Configures the first pipeline version, created atomically alongside the pipeline.
 * Providing this sub-input signals that a first version should be created.
 *
 * Provide exactly one of `zipfile` (base64-encoded ZIP) or `files` (list of source files
 * the server will zip up). `files` requires a `pipeline.py` at the root.
 */
export type CreatePipelineVersionInput = {
  config?: InputMaybe<Scalars['JSON']['input']>;
  description?: InputMaybe<Scalars['String']['input']>;
  externalLink?: InputMaybe<Scalars['URL']['input']>;
  files?: InputMaybe<Array<PipelineFileInput>>;
  name?: InputMaybe<Scalars['String']['input']>;
  parameters?: InputMaybe<Array<ParameterInput>>;
  timeout?: InputMaybe<Scalars['Int']['input']>;
  zipfile?: InputMaybe<Scalars['String']['input']>;
};

/** Errors that can occur when creating a saved query. */
export enum CreateSavedQueryError {
  InvalidParameters = 'INVALID_PARAMETERS',
  InvalidTemplate = 'INVALID_TEMPLATE',
  PermissionDenied = 'PERMISSION_DENIED',
  /** The query's history could not be recorded, so nothing was saved. Retrying is safe. */
  VersioningUnavailable = 'VERSIONING_UNAVAILABLE',
  WorkspaceNotFound = 'WORKSPACE_NOT_FOUND'
}

/** Input for creating a saved query. */
export type CreateSavedQueryInput = {
  content: Scalars['String']['input'];
  description?: InputMaybe<Scalars['String']['input']>;
  name: Scalars['String']['input'];
  parameters?: InputMaybe<Array<SavedQueryParameterInput>>;
  /** Defaults to PRIVATE when omitted. */
  visibility?: InputMaybe<SavedQueryVisibility>;
  workspaceSlug: Scalars['String']['input'];
};

/** Result of creating a saved query. */
export type CreateSavedQueryResult = {
  __typename?: 'CreateSavedQueryResult';
  errors: Array<CreateSavedQueryError>;
  savedQuery?: Maybe<SavedQuery>;
  success: Scalars['Boolean']['output'];
};

/**
 * The CreateSelfHostedOrganizationInput type represents the input for the createSelfHostedOrganization mutation.
 * Used by superusers to provision a subscription-less organization (self-hosted mode).
 */
export type CreateSelfHostedOrganizationInput = {
  /** The name of the organization. */
  name: Scalars['String']['input'];
  /**
   * The short name of the organization (max 5 uppercase letters).
   * If not provided, it will be auto-generated from the name.
   */
  shortName?: InputMaybe<Scalars['String']['input']>;
};

/** The CreateTeamError enum represents the possible errors that can occur during the createTeam mutation. */
export enum CreateTeamError {
  /** Indicates that a team with the same name already exists. */
  NameDuplicate = 'NAME_DUPLICATE',
  /** Indicates that the user does not have permission to create a team. */
  PermissionDenied = 'PERMISSION_DENIED'
}

/** The CreateTeamInput type represents the input for the createTeam mutation. */
export type CreateTeamInput = {
  /** The name of the team. */
  name: Scalars['String']['input'];
};

/** The CreateTeamResult type represents the result of the createTeam mutation. */
export type CreateTeamResult = {
  __typename?: 'CreateTeamResult';
  /** The list of errors that occurred during the createTeam mutation. */
  errors: Array<CreateTeamError>;
  /** Indicates whether the createTeam mutation was successful. */
  success: Scalars['Boolean']['output'];
  /** The created team object. */
  team?: Maybe<Team>;
};

/** Represents the permission details for creating a template version. */
export type CreateTemplateVersionPermission = {
  __typename?: 'CreateTemplateVersionPermission';
  isAllowed: Scalars['Boolean']['output'];
  reasons: Array<CreateTemplateVersionPermissionReason>;
};

/** Enum representing the possible reasons preventing the creation of a template version. */
export enum CreateTemplateVersionPermissionReason {
  NoNewTemplateVersionAvailable = 'NO_NEW_TEMPLATE_VERSION_AVAILABLE',
  PermissionDenied = 'PERMISSION_DENIED',
  PipelineIsAlreadyFromTemplate = 'PIPELINE_IS_ALREADY_FROM_TEMPLATE',
  PipelineIsNotebook = 'PIPELINE_IS_NOTEBOOK'
}

/** Represents the error message for a web app creation. */
export enum CreateWebappError {
  AlreadyExists = 'ALREADY_EXISTS',
  InvalidUrl = 'INVALID_URL',
  PermissionDenied = 'PERMISSION_DENIED',
  SupersetInstanceNotFound = 'SUPERSET_INSTANCE_NOT_FOUND',
  SupersetNotConfigured = 'SUPERSET_NOT_CONFIGURED',
  WebappsNotConfigured = 'WEBAPPS_NOT_CONFIGURED',
  WorkspaceNotFound = 'WORKSPACE_NOT_FOUND'
}

/** Represents the input for creating a web app. */
export type CreateWebappInput = {
  allowedOperations?: InputMaybe<Array<WebappOperationScope>>;
  description?: InputMaybe<Scalars['String']['input']>;
  icon?: InputMaybe<Scalars['String']['input']>;
  isPublic?: InputMaybe<Scalars['Boolean']['input']>;
  name: Scalars['String']['input'];
  source: WebappSourceInput;
  workspaceSlug: Scalars['String']['input'];
};

/** Represents the result of creating a web app. */
export type CreateWebappResult = {
  __typename?: 'CreateWebappResult';
  errors: Array<CreateWebappError>;
  success: Scalars['Boolean']['output'];
  webapp?: Maybe<Webapp>;
};

/** Enum representing the possible errors that can occur when creating a workspace. */
export enum CreateWorkspaceError {
  InvalidSlug = 'INVALID_SLUG',
  OrganizationNotFound = 'ORGANIZATION_NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED',
  WorkspacesLimitReached = 'WORKSPACES_LIMIT_REACHED'
}

/** Represents the input for creating a workspace. */
export type CreateWorkspaceInput = {
  configuration?: InputMaybe<Scalars['JSON']['input']>;
  countries?: InputMaybe<Array<CountryInput>>;
  description?: InputMaybe<Scalars['String']['input']>;
  loadSampleData?: InputMaybe<Scalars['Boolean']['input']>;
  name: Scalars['String']['input'];
  organizationId: Scalars['UUID']['input'];
  slug?: InputMaybe<Scalars['String']['input']>;
};

/** Represents the permission details for creating a workspace. */
export type CreateWorkspacePermission = {
  __typename?: 'CreateWorkspacePermission';
  isAllowed: Scalars['Boolean']['output'];
  reasons: Array<CreateWorkspacePermissionReason>;
};

/** Enum representing the possible reasons preventing workspace creation. */
export enum CreateWorkspacePermissionReason {
  PermissionDenied = 'PERMISSION_DENIED',
  WorkspacesLimitReached = 'WORKSPACES_LIMIT_REACHED'
}

/** Represents the result of creating a workspace. */
export type CreateWorkspaceResult = {
  __typename?: 'CreateWorkspaceResult';
  errors: Array<CreateWorkspaceError>;
  success: Scalars['Boolean']['output'];
  workspace?: Maybe<Workspace>;
};

/** Custom connection object */
export type CustomConnection = Connection & {
  __typename?: 'CustomConnection';
  createdAt: Scalars['DateTime']['output'];
  description?: Maybe<Scalars['String']['output']>;
  fields: Array<ConnectionField>;
  id: Scalars['String']['output'];
  name: Scalars['String']['output'];
  permissions: ConnectionPermissions;
  proxy?: Maybe<ConnectionProxy>;
  slug: Scalars['String']['output'];
  type: ConnectionType;
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  user?: Maybe<User>;
};

export type Dag = {
  __typename?: 'DAG';
  countries: Array<Country>;
  description?: Maybe<Scalars['String']['output']>;
  externalId: Scalars['String']['output'];
  externalUrl?: Maybe<Scalars['URL']['output']>;
  formCode?: Maybe<Scalars['String']['output']>;
  id: Scalars['UUID']['output'];
  label: Scalars['String']['output'];
  runs: DagRunPage;
  schedule?: Maybe<Scalars['String']['output']>;
  tags: Array<Tag>;
  template: DagTemplate;
  user?: Maybe<User>;
};


export type DagRunsArgs = {
  orderBy?: InputMaybe<DagRunOrderBy>;
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
};

export type DagPage = {
  __typename?: 'DAGPage';
  items: Array<Dag>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

export type DagRun = {
  __typename?: 'DAGRun';
  config?: Maybe<Scalars['JSON']['output']>;
  duration?: Maybe<Scalars['Int']['output']>;
  executionDate?: Maybe<Scalars['DateTime']['output']>;
  externalId?: Maybe<Scalars['String']['output']>;
  externalUrl?: Maybe<Scalars['URL']['output']>;
  id: Scalars['UUID']['output'];
  isFavorite: Scalars['Boolean']['output'];
  label?: Maybe<Scalars['String']['output']>;
  lastRefreshedAt?: Maybe<Scalars['DateTime']['output']>;
  logs?: Maybe<Scalars['String']['output']>;
  messages: Array<DagRunMessage>;
  outputs: Array<DagRunOutput>;
  progress: Scalars['Int']['output'];
  status: DagRunStatus;
  triggerMode?: Maybe<DagRunTrigger>;
  user?: Maybe<User>;
};

export type DagRunMessage = {
  __typename?: 'DAGRunMessage';
  message: Scalars['String']['output'];
  priority: Scalars['String']['output'];
  timestamp?: Maybe<Scalars['DateTime']['output']>;
};

export enum DagRunOrderBy {
  ExecutionDateAsc = 'EXECUTION_DATE_ASC',
  ExecutionDateDesc = 'EXECUTION_DATE_DESC'
}

export type DagRunOutput = {
  __typename?: 'DAGRunOutput';
  title: Scalars['String']['output'];
  uri: Scalars['String']['output'];
};

export type DagRunPage = {
  __typename?: 'DAGRunPage';
  items: Array<DagRun>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

export enum DagRunStatus {
  Failed = 'failed',
  Queued = 'queued',
  Running = 'running',
  Stopped = 'stopped',
  Success = 'success',
  Terminating = 'terminating'
}

export enum DagRunTrigger {
  Manual = 'MANUAL',
  Scheduled = 'SCHEDULED'
}

export type DagTemplate = {
  __typename?: 'DAGTemplate';
  code: Scalars['String']['output'];
  description?: Maybe<Scalars['String']['output']>;
  sampleConfig?: Maybe<Scalars['JSON']['output']>;
};

/** DHIS2 connection object */
export type Dhis2Connection = Connection & {
  __typename?: 'DHIS2Connection';
  createdAt: Scalars['DateTime']['output'];
  description?: Maybe<Scalars['String']['output']>;
  fields: Array<ConnectionField>;
  id: Scalars['String']['output'];
  name: Scalars['String']['output'];
  permissions: ConnectionPermissions;
  queryMetadata: Dhis2QueryResultPage;
  slug: Scalars['String']['output'];
  status: Dhis2ConnectionStatus;
  type: ConnectionType;
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  user?: Maybe<User>;
};


/** DHIS2 connection object */
export type Dhis2ConnectionQueryMetadataArgs = {
  filters?: InputMaybe<Array<Scalars['String']['input']>>;
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
  type: Dhis2MetadataType;
};

/** DHIS2 connection error */
export enum Dhis2ConnectionError {
  RequestError = 'REQUEST_ERROR',
  UnknownError = 'UNKNOWN_ERROR'
}

/** DHIS2 connection status */
export enum Dhis2ConnectionStatus {
  Down = 'DOWN',
  Unknown = 'UNKNOWN',
  Up = 'UP'
}

/** DHIS2 metadata item */
export type Dhis2MetadataItem = {
  __typename?: 'DHIS2MetadataItem';
  id?: Maybe<Scalars['String']['output']>;
  label: Scalars['String']['output'];
};

/** Enum representing the type of a DHIS2 metadata item. */
export enum Dhis2MetadataType {
  Datasets = 'DATASETS',
  DataElements = 'DATA_ELEMENTS',
  DataElementGroups = 'DATA_ELEMENT_GROUPS',
  Indicators = 'INDICATORS',
  IndicatorGroups = 'INDICATOR_GROUPS',
  OrgUnits = 'ORG_UNITS',
  OrgUnitGroups = 'ORG_UNIT_GROUPS',
  OrgUnitLevels = 'ORG_UNIT_LEVELS'
}

/** DHIS2 metadata query result */
export type Dhis2QueryResultPage = {
  __typename?: 'DHIS2QueryResultPage';
  error?: Maybe<Dhis2ConnectionError>;
  items?: Maybe<Array<Dhis2MetadataItem>>;
  pageNumber: Scalars['Int']['output'];
  success: Scalars['Boolean']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

export type Database = {
  __typename?: 'Database';
  credentials?: Maybe<DatabaseCredentials>;
  /**
   * Runs a read-only SQL query against the workspace database and returns the result.
   * `maxRows` caps the number of returned rows; it defaults to 50 when omitted and is
   * itself capped to a server-side hard limit. `origin` identifies where the query comes
   * from for auditing purposes; it defaults to OTHER.
   */
  executeSQL: ExecuteSqlResult;
  readOnlyCredentials?: Maybe<DatabaseCredentials>;
  table?: Maybe<DatabaseTable>;
  tables: DatabaseTablePage;
};


export type DatabaseExecuteSqlArgs = {
  maxRows?: InputMaybe<Scalars['Int']['input']>;
  origin?: InputMaybe<ExecuteSqlOrigin>;
  query: Scalars['String']['input'];
};


export type DatabaseTableArgs = {
  name: Scalars['String']['input'];
};


export type DatabaseTablesArgs = {
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
  withColumns?: InputMaybe<Scalars['Boolean']['input']>;
  withCounts?: InputMaybe<Scalars['Boolean']['input']>;
};

export type DatabaseCredentials = {
  __typename?: 'DatabaseCredentials';
  dbName: Scalars['String']['output'];
  host: Scalars['String']['output'];
  password: Scalars['String']['output'];
  port: Scalars['Int']['output'];
  url: Scalars['String']['output'];
  username: Scalars['String']['output'];
};

/** Represents a database table. */
export type DatabaseTable = {
  __typename?: 'DatabaseTable';
  /** The columns of the table. */
  columns: Array<TableColumn>;
  /** The number of rows in the table. */
  count?: Maybe<Scalars['Int']['output']>;
  /** The name of the table. */
  name: Scalars['String']['output'];
  /** Retrieves a paginated list of rows from the table. */
  rows: TableRowsPage;
  /** A sample row from the table. */
  sample: Scalars['JSON']['output'];
};


/** Represents a database table. */
export type DatabaseTableRowsArgs = {
  direction: OrderByDirection;
  orderBy: Scalars['String']['input'];
  page: Scalars['Int']['input'];
  perPage?: InputMaybe<Scalars['Int']['input']>;
};

/** Represents a paginated list of database tables. */
export type DatabaseTablePage = {
  __typename?: 'DatabaseTablePage';
  /** The tables in the current page. */
  items: Array<DatabaseTable>;
  /** The page number of the result. */
  pageNumber: Scalars['Int']['output'];
  /** The total number of items. */
  totalItems: Scalars['Int']['output'];
  /** The total number of pages. */
  totalPages: Scalars['Int']['output'];
};

export type DatabaseTableResult = SearchResult & {
  __typename?: 'DatabaseTableResult';
  databaseTable: DatabaseTable;
  score: Scalars['Float']['output'];
  workspace: Workspace;
};

export type DatabaseTableResultPage = {
  __typename?: 'DatabaseTableResultPage';
  items: Array<DatabaseTableResult>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

/** Dataset is a collection of files that are related to each other and are versioned. */
export type Dataset = MetadataObject & {
  __typename?: 'Dataset';
  attributes: Array<MetadataAttribute>;
  createdAt: Scalars['DateTime']['output'];
  /** Hidden from callers who see the dataset only because it is public. */
  createdBy?: Maybe<User>;
  description?: Maybe<Scalars['String']['output']>;
  id: Scalars['ID']['output'];
  latestVersion?: Maybe<DatasetVersion>;
  links: DatasetLinkPage;
  name: Scalars['String']['output'];
  /** Name of the organization of the dataset's workspace, readable by anyone who can see the dataset. */
  organizationName?: Maybe<Scalars['String']['output']>;
  permissions: DatasetPermissions;
  /** Slug unique across the whole instance, used for permalinks. Only set once the dataset needs one. */
  publicSlug?: Maybe<Scalars['String']['output']>;
  /** @deprecated Use `visibility`. */
  sharedWithOrganization: Scalars['Boolean']['output'];
  slug: Scalars['String']['output'];
  targetId: Scalars['OpaqueID']['output'];
  updatedAt: Scalars['DateTime']['output'];
  version?: Maybe<DatasetVersion>;
  versions: DatasetVersionPage;
  visibility: DatasetVisibility;
  /** Hidden from callers who see the dataset only because it is public. */
  workspace?: Maybe<Workspace>;
  /** Name of the dataset's workspace, readable by anyone who can see the dataset. */
  workspaceName?: Maybe<Scalars['String']['output']>;
};


/** Dataset is a collection of files that are related to each other and are versioned. */
export type DatasetLinksArgs = {
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
};


/** Dataset is a collection of files that are related to each other and are versioned. */
export type DatasetVersionArgs = {
  id: Scalars['ID']['input'];
};


/** Dataset is a collection of files that are related to each other and are versioned. */
export type DatasetVersionsArgs = {
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
};

/** File sample for dataset file */
export type DatasetFileSample = {
  __typename?: 'DatasetFileSample';
  sample?: Maybe<Scalars['JSON']['output']>;
  status: FileSampleStatus;
  statusReason?: Maybe<Scalars['String']['output']>;
};

/** A link of a dataset with a workspace. */
export type DatasetLink = {
  __typename?: 'DatasetLink';
  createdAt: Scalars['DateTime']['output'];
  createdBy?: Maybe<User>;
  dataset: Dataset;
  id: Scalars['ID']['output'];
  isPinned: Scalars['Boolean']['output'];
  permissions: DatasetLinkPermissions;
  workspace: Workspace;
};

/** A page of dataset links. */
export type DatasetLinkPage = {
  __typename?: 'DatasetLinkPage';
  items: Array<DatasetLink>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

/** Permissions of a dataset link. */
export type DatasetLinkPermissions = {
  __typename?: 'DatasetLinkPermissions';
  /** Permissions to delete the link between the workspace and the dataset */
  delete: Scalars['Boolean']['output'];
  /** Permissions to pin the dataset for the workspace */
  pin: Scalars['Boolean']['output'];
};

/** A page of datasets. */
export type DatasetPage = {
  __typename?: 'DatasetPage';
  items: Array<Dataset>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

/** Permissions of a dataset. */
export type DatasetPermissions = {
  __typename?: 'DatasetPermissions';
  /** Permissions to create a new version of the dataset */
  createVersion: Scalars['Boolean']['output'];
  /** Permissions to delete the dataset */
  delete: Scalars['Boolean']['output'];
  /** Permission to make the dataset public, or to take a public dataset back to the organization or workspace. */
  share: Scalars['Boolean']['output'];
  /** Permissions to edit the dataset */
  update: Scalars['Boolean']['output'];
};

export type DatasetResult = SearchResult & {
  __typename?: 'DatasetResult';
  dataset: Dataset;
  score: Scalars['Float']['output'];
};

export type DatasetResultPage = {
  __typename?: 'DatasetResultPage';
  items: Array<DatasetResult>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

/** A version of a dataset. A version is a snapshot of the dataset at a point in time. */
export type DatasetVersion = MetadataObject & {
  __typename?: 'DatasetVersion';
  attributes: Array<MetadataAttribute>;
  changelog?: Maybe<Scalars['String']['output']>;
  createdAt: Scalars['DateTime']['output'];
  /** Hidden from callers who see the dataset only because it is public. */
  createdBy?: Maybe<User>;
  dataset: Dataset;
  /** @deprecated use changelog instead */
  description?: Maybe<Scalars['String']['output']>;
  fileByName?: Maybe<DatasetVersionFile>;
  files: DatasetVersionFilePage;
  id: Scalars['ID']['output'];
  name: Scalars['String']['output'];
  permissions: DatasetVersionPermissions;
  targetId: Scalars['OpaqueID']['output'];
};


/** A version of a dataset. A version is a snapshot of the dataset at a point in time. */
export type DatasetVersionFileByNameArgs = {
  name: Scalars['String']['input'];
};


/** A version of a dataset. A version is a snapshot of the dataset at a point in time. */
export type DatasetVersionFilesArgs = {
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
};

/** A file in a dataset version. */
export type DatasetVersionFile = MetadataObject & {
  __typename?: 'DatasetVersionFile';
  attributes: Array<MetadataAttribute>;
  /** Column names in file order, when profiling succeeded. */
  columns?: Maybe<Array<Scalars['String']['output']>>;
  contentType: Scalars['String']['output'];
  createdAt: Scalars['DateTime']['output'];
  /** Hidden from callers who see the dataset only because it is public. */
  createdBy?: Maybe<User>;
  downloadUrl?: Maybe<Scalars['String']['output']>;
  fileSample?: Maybe<DatasetFileSample>;
  filename: Scalars['String']['output'];
  id: Scalars['ID']['output'];
  properties?: Maybe<Scalars['JSON']['output']>;
  rows?: Maybe<Scalars['Int']['output']>;
  size: Scalars['BigInt']['output'];
  targetId: Scalars['OpaqueID']['output'];
  uri: Scalars['String']['output'];
};


/** A file in a dataset version. */
export type DatasetVersionFileDownloadUrlArgs = {
  attachment?: InputMaybe<Scalars['Boolean']['input']>;
};

/** Inline file content to include when creating a dataset version. */
export type DatasetVersionFileContentInput = {
  content: Scalars['String']['input'];
  contentType: Scalars['String']['input'];
  uri: Scalars['String']['input'];
};

/** A page of dataset version files. */
export type DatasetVersionFilePage = {
  __typename?: 'DatasetVersionFilePage';
  items: Array<DatasetVersionFile>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

/** A page of dataset versions. */
export type DatasetVersionPage = {
  __typename?: 'DatasetVersionPage';
  items: Array<DatasetVersion>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

/** Permissions of a dataset version. */
export type DatasetVersionPermissions = {
  __typename?: 'DatasetVersionPermissions';
  /** Permissions to delete the dataset version */
  delete: Scalars['Boolean']['output'];
  /** Permissions to download the content of the dataset version */
  download: Scalars['Boolean']['output'];
  /** Permissions to update the dataset version */
  update: Scalars['Boolean']['output'];
};

/** Who a dataset is visible to. */
export enum DatasetVisibility {
  /** Every member of the organization. */
  Organization = 'ORGANIZATION',
  /** Every member of the organization, and anyone with its public link. */
  Public = 'PUBLIC',
  /** The members of the workspaces the dataset is shared with. */
  Workspace = 'WORKSPACE'
}

/** Represents the error types for declining a workspace invitation. */
export enum DeclineWorkspaceInvitationError {
  InvitationNotFound = 'INVITATION_NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

/** Represents the input for declining a workspace invitation. */
export type DeclineWorkspaceInvitationInput = {
  invitationId: Scalars['UUID']['input'];
};

/** Represents the result of declining a workspace invitation. */
export type DeclineWorkspaceInvitationResult = {
  __typename?: 'DeclineWorkspaceInvitationResult';
  errors: Array<DeclineWorkspaceInvitationError>;
  invitation?: Maybe<WorkspaceInvitation>;
  success: Scalars['Boolean']['output'];
};

export enum DeleteAccessmodAnalysisError {
  DeleteFailed = 'DELETE_FAILED',
  NotFound = 'NOT_FOUND'
}

export type DeleteAccessmodAnalysisInput = {
  id: Scalars['String']['input'];
};

export type DeleteAccessmodAnalysisResult = {
  __typename?: 'DeleteAccessmodAnalysisResult';
  errors: Array<DeleteAccessmodAnalysisError>;
  success: Scalars['Boolean']['output'];
};

export enum DeleteAccessmodFilesetError {
  FilesetInUse = 'FILESET_IN_USE',
  NotFound = 'NOT_FOUND'
}

export type DeleteAccessmodFilesetInput = {
  id: Scalars['String']['input'];
};

export type DeleteAccessmodFilesetResult = {
  __typename?: 'DeleteAccessmodFilesetResult';
  errors: Array<DeleteAccessmodFilesetError>;
  success: Scalars['Boolean']['output'];
};

export enum DeleteAccessmodProjectError {
  NotFound = 'NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

export type DeleteAccessmodProjectInput = {
  id: Scalars['String']['input'];
};

export enum DeleteAccessmodProjectMemberError {
  NotFound = 'NOT_FOUND',
  NotImplemented = 'NOT_IMPLEMENTED',
  PermissionDenied = 'PERMISSION_DENIED'
}

export type DeleteAccessmodProjectMemberInput = {
  id: Scalars['String']['input'];
};

export type DeleteAccessmodProjectMemberResult = {
  __typename?: 'DeleteAccessmodProjectMemberResult';
  errors: Array<DeleteAccessmodProjectMemberError>;
  success: Scalars['Boolean']['output'];
};

export type DeleteAccessmodProjectResult = {
  __typename?: 'DeleteAccessmodProjectResult';
  errors: Array<DeleteAccessmodProjectError>;
  success: Scalars['Boolean']['output'];
};

/** Errors that can occur when deleting an object from a workspace's bucket. */
export enum DeleteBucketObjectError {
  InvalidPath = 'INVALID_PATH',
  NotFound = 'NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

/** Input for deleting an object from a workspace's bucket. */
export type DeleteBucketObjectInput = {
  objectKey: Scalars['String']['input'];
  workspaceSlug: Scalars['String']['input'];
};

/** The result of deleting an object from a workspace's bucket. */
export type DeleteBucketObjectResult = {
  __typename?: 'DeleteBucketObjectResult';
  errors: Array<DeleteBucketObjectError>;
  success: Scalars['Boolean']['output'];
};

/** Represents the error types for deleting a connection. */
export enum DeleteConnectionError {
  NotFound = 'NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

/** Represents the input for deleting a connection. */
export type DeleteConnectionInput = {
  id: Scalars['String']['input'];
};

/** Represents the result of deleting a connection. */
export type DeleteConnectionResult = {
  __typename?: 'DeleteConnectionResult';
  errors: Array<DeleteConnectionError>;
  success: Scalars['Boolean']['output'];
};

/** Errors that can occur when deleting a dataset. */
export enum DeleteDatasetError {
  DatasetNotFound = 'DATASET_NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

/** Input for deleting a dataset. */
export type DeleteDatasetInput = {
  id: Scalars['ID']['input'];
};

/** Errors that can occur when deleting a dataset link. */
export enum DeleteDatasetLinkError {
  NotFound = 'NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

/** Input for deleting a dataset link. */
export type DeleteDatasetLinkInput = {
  id: Scalars['ID']['input'];
};

/** Result of deleting a dataset link. */
export type DeleteDatasetLinkResult = {
  __typename?: 'DeleteDatasetLinkResult';
  errors: Array<DeleteDatasetLinkError>;
  success: Scalars['Boolean']['output'];
};

/** Result of deleting a dataset. */
export type DeleteDatasetResult = {
  __typename?: 'DeleteDatasetResult';
  errors: Array<DeleteDatasetError>;
  success: Scalars['Boolean']['output'];
};

/** Errors that can occur when deleting a dataset version. */
export enum DeleteDatasetVersionError {
  PermissionDenied = 'PERMISSION_DENIED',
  VersionNotFound = 'VERSION_NOT_FOUND'
}

/** Input for deleting a dataset version. */
export type DeleteDatasetVersionInput = {
  versionId: Scalars['ID']['input'];
};

/** Result of deleting a dataset version. */
export type DeleteDatasetVersionResult = {
  __typename?: 'DeleteDatasetVersionResult';
  errors: Array<DeleteDatasetVersionError>;
  success: Scalars['Boolean']['output'];
};

/** The DeleteExternalCollaboratorError enum represents the possible errors that can occur during the deleteExternalCollaborator mutation. */
export enum DeleteExternalCollaboratorError {
  /** Indicates that the organization was not found. */
  OrganizationNotFound = 'ORGANIZATION_NOT_FOUND',
  /** Indicates that the user does not have permission to delete external collaborators. */
  PermissionDenied = 'PERMISSION_DENIED',
  /** Indicates that the user was not found. */
  UserNotFound = 'USER_NOT_FOUND'
}

/** The DeleteExternalCollaboratorInput type represents the input for the deleteExternalCollaborator mutation. */
export type DeleteExternalCollaboratorInput = {
  /** The unique identifier of the organization. */
  organizationId: Scalars['UUID']['input'];
  /** The unique identifier of the user to remove as an external collaborator. */
  userId: Scalars['UUID']['input'];
};

/** The DeleteExternalCollaboratorResult type represents the result of the deleteExternalCollaborator mutation. */
export type DeleteExternalCollaboratorResult = {
  __typename?: 'DeleteExternalCollaboratorResult';
  /** The list of errors that occurred during the deleteExternalCollaborator mutation. */
  errors: Array<DeleteExternalCollaboratorError>;
  /** Indicates whether the deleteExternalCollaborator mutation was successful. */
  success: Scalars['Boolean']['output'];
};

/** The DeleteMembershipError enum represents the possible errors that can occur during the deleteMembership mutation. */
export enum DeleteMembershipError {
  /** Indicates that the membership was not found. */
  NotFound = 'NOT_FOUND',
  /** Indicates that the user does not have permission to delete the membership. */
  PermissionDenied = 'PERMISSION_DENIED'
}

/** The DeleteMembershipInput type represents the input for the deleteMembership mutation. */
export type DeleteMembershipInput = {
  /** The unique identifier of the membership to delete. */
  id: Scalars['UUID']['input'];
};

/** The DeleteMembershipResult type represents the result of the deleteMembership mutation. */
export type DeleteMembershipResult = {
  __typename?: 'DeleteMembershipResult';
  /** The list of errors that occurred during the deleteMembership mutation. */
  errors: Array<DeleteMembershipError>;
  /** Indicates whether the deleteMembership mutation was successful. */
  success: Scalars['Boolean']['output'];
};

/** Errors that can occur when deleting an attribute. */
export enum DeleteMetadataAttributeError {
  MetadataAttributeNotFound = 'METADATA_ATTRIBUTE_NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED',
  TargetNotFound = 'TARGET_NOT_FOUND'
}

/** Input to delete custom attribute */
export type DeleteMetadataAttributeInput = {
  key: Scalars['String']['input'];
  targetId: Scalars['OpaqueID']['input'];
};

export type DeleteMetadataAttributeResult = {
  __typename?: 'DeleteMetadataAttributeResult';
  errors: Array<DeleteMetadataAttributeError>;
  success: Scalars['Boolean']['output'];
};

/** The DeleteOrganizationError enum represents the possible errors that can occur during the deleteOrganization mutation. */
export enum DeleteOrganizationError {
  /** Indicates that the organization was not found. */
  NotFound = 'NOT_FOUND',
  /** Indicates that the user does not have permission to delete the organization. */
  PermissionDenied = 'PERMISSION_DENIED'
}

/** The DeleteOrganizationInput type represents the input for the deleteOrganization mutation. */
export type DeleteOrganizationInput = {
  /** The unique identifier of the organization. */
  id: Scalars['UUID']['input'];
};

/** The DeleteOrganizationInvitationError enum represents the possible errors that can occur during the deleteOrganizationInvitation mutation. */
export enum DeleteOrganizationInvitationError {
  InvitationNotFound = 'INVITATION_NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

/** The DeleteOrganizationInvitationInput type represents the input for the deleteOrganizationInvitation mutation. */
export type DeleteOrganizationInvitationInput = {
  /** The unique identifier of the organization invitation to delete. */
  id: Scalars['UUID']['input'];
};

/** The DeleteOrganizationInvitationResult type represents the result of the deleteOrganizationInvitation mutation. */
export type DeleteOrganizationInvitationResult = {
  __typename?: 'DeleteOrganizationInvitationResult';
  errors: Array<DeleteOrganizationInvitationError>;
  success: Scalars['Boolean']['output'];
};

/** The DeleteOrganizationMemberError enum represents the possible errors that can occur during the deleteOrganizationMember mutation. */
export enum DeleteOrganizationMemberError {
  /** Indicates that users cannot delete themselves from an organization. */
  CannotDeleteSelf = 'CANNOT_DELETE_SELF',
  /** Indicates that the organization membership was not found. */
  NotFound = 'NOT_FOUND',
  /** Indicates that the user does not have permission to delete the organization membership. */
  PermissionDenied = 'PERMISSION_DENIED'
}

/** The DeleteOrganizationMemberInput type represents the input for the deleteOrganizationMember mutation. */
export type DeleteOrganizationMemberInput = {
  /** The unique identifier of the organization membership to delete. */
  id: Scalars['UUID']['input'];
};

/** The DeleteOrganizationMemberResult type represents the result of the deleteOrganizationMember mutation. */
export type DeleteOrganizationMemberResult = {
  __typename?: 'DeleteOrganizationMemberResult';
  /** The list of errors that occurred during the deleteOrganizationMember mutation. */
  errors: Array<DeleteOrganizationMemberError>;
  /** Indicates whether the deleteOrganizationMember mutation was successful. */
  success: Scalars['Boolean']['output'];
};

/** The DeleteOrganizationResult type represents the result of the deleteOrganization mutation. */
export type DeleteOrganizationResult = {
  __typename?: 'DeleteOrganizationResult';
  /** The list of errors that occurred during the deleteOrganization mutation. */
  errors: Array<DeleteOrganizationError>;
  /** Indicates whether the deleteOrganization mutation was successful. */
  success: Scalars['Boolean']['output'];
};

/** Represents the input for deleting a pipeline. */
export type DeletePipelineInput = {
  id: Scalars['UUID']['input'];
};

/** Represents the input for deleting a pipeline recipient. */
export type DeletePipelineRecipientInput = {
  recipientId: Scalars['UUID']['input'];
};

export type DeletePipelineRecipientResult = {
  __typename?: 'DeletePipelineRecipientResult';
  errors: Array<PipelineRecipientError>;
  success: Scalars['Boolean']['output'];
};

/** Represents the result of deleting a pipeline. */
export type DeletePipelineResult = {
  __typename?: 'DeletePipelineResult';
  errors: Array<PipelineError>;
  success: Scalars['Boolean']['output'];
};

/** Represents the input for deleting a pipeline template. */
export type DeletePipelineTemplateInput = {
  id: Scalars['UUID']['input'];
};

/** Represents the result of deleting a template. */
export type DeletePipelineTemplateResult = {
  __typename?: 'DeletePipelineTemplateResult';
  errors: Array<PipelineTemplateError>;
  success: Scalars['Boolean']['output'];
};

export enum DeletePipelineVersionError {
  PermissionDenied = 'PERMISSION_DENIED',
  PipelineNotFound = 'PIPELINE_NOT_FOUND',
  PipelineVersionNotFound = 'PIPELINE_VERSION_NOT_FOUND'
}

/** Represents the input for deleting a pipeline version. */
export type DeletePipelineVersionInput = {
  id: Scalars['UUID']['input'];
};

/** Represents the result of deleting a pipeline version. */
export type DeletePipelineVersionResult = {
  __typename?: 'DeletePipelineVersionResult';
  errors: Array<DeletePipelineVersionError>;
  success: Scalars['Boolean']['output'];
};

/** Errors that can occur when deleting a saved query. */
export enum DeleteSavedQueryError {
  PermissionDenied = 'PERMISSION_DENIED',
  SavedQueryNotFound = 'SAVED_QUERY_NOT_FOUND'
}

/** Input for deleting a saved query. */
export type DeleteSavedQueryInput = {
  id: Scalars['ID']['input'];
};

/** Result of deleting a saved query. */
export type DeleteSavedQueryResult = {
  __typename?: 'DeleteSavedQueryResult';
  errors: Array<DeleteSavedQueryError>;
  success: Scalars['Boolean']['output'];
};

/** The DeleteTeamError enum represents the possible errors that can occur during the deleteTeam mutation. */
export enum DeleteTeamError {
  /** Indicates that the team was not found. */
  NotFound = 'NOT_FOUND',
  /** Indicates that the user does not have permission to delete the team. */
  PermissionDenied = 'PERMISSION_DENIED'
}

/** The DeleteTeamInput type represents the input for the deleteTeam mutation. */
export type DeleteTeamInput = {
  /** The unique identifier of the team to delete. */
  id: Scalars['UUID']['input'];
};

/** The DeleteTeamResult type represents the result of the deleteTeam mutation. */
export type DeleteTeamResult = {
  __typename?: 'DeleteTeamResult';
  /** The list of errors that occurred during the deleteTeam mutation. */
  errors: Array<DeleteTeamError>;
  /** Indicates whether the deleteTeam mutation was successful. */
  success: Scalars['Boolean']['output'];
};

export enum DeleteTemplateVersionError {
  PermissionDenied = 'PERMISSION_DENIED',
  TemplateVersionNotFound = 'TEMPLATE_VERSION_NOT_FOUND'
}

/** Represents the input for deleting a template version. */
export type DeleteTemplateVersionInput = {
  id: Scalars['UUID']['input'];
};

/** Represents the result of deleting a template version. */
export type DeleteTemplateVersionResult = {
  __typename?: 'DeleteTemplateVersionResult';
  errors: Array<DeleteTemplateVersionError>;
  success: Scalars['Boolean']['output'];
};

/** Represents the error message for a web app deletion. */
export enum DeleteWebappError {
  PermissionDenied = 'PERMISSION_DENIED',
  WebappsNotConfigured = 'WEBAPPS_NOT_CONFIGURED',
  WebappNotFound = 'WEBAPP_NOT_FOUND'
}

/** Represents the input for deleting a web app. */
export type DeleteWebappInput = {
  id: Scalars['UUID']['input'];
};

/** Represents the result of deleting a web app. */
export type DeleteWebappResult = {
  __typename?: 'DeleteWebappResult';
  errors: Array<DeleteWebappError>;
  success: Scalars['Boolean']['output'];
};

export enum DeleteWorkspaceDatabaseTableError {
  PermissionDenied = 'PERMISSION_DENIED',
  TableNotFound = 'TABLE_NOT_FOUND',
  WorkspaceNotFound = 'WORKSPACE_NOT_FOUND'
}

/** Represents the input for deleting a database table in a workspace. */
export type DeleteWorkspaceDatabaseTableInput = {
  table: Scalars['String']['input'];
  workspaceSlug: Scalars['String']['input'];
};

/** Represents the result of deleting a database table in a workspace. */
export type DeleteWorkspaceDatabaseTableResult = {
  __typename?: 'DeleteWorkspaceDatabaseTableResult';
  errors: Array<DeleteWorkspaceDatabaseTableError>;
  success: Scalars['Boolean']['output'];
};

/** Enum representing the possible errors that can occur when deleting a workspace. */
export enum DeleteWorkspaceError {
  NotFound = 'NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

/** Represents the input for deleting a workspace. */
export type DeleteWorkspaceInput = {
  slug: Scalars['String']['input'];
};

/** Represents the error types for deleting a workspace invitation. */
export enum DeleteWorkspaceInvitationError {
  InvitationNotFound = 'INVITATION_NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

/** Represents the input for deleting a workspace invitation. */
export type DeleteWorkspaceInvitationInput = {
  invitationId: Scalars['UUID']['input'];
};

/** Represents the result of deleting a workspace invitation. */
export type DeleteWorkspaceInvitationResult = {
  __typename?: 'DeleteWorkspaceInvitationResult';
  errors: Array<DeleteWorkspaceInvitationError>;
  success: Scalars['Boolean']['output'];
};

/** Enum representing the possible errors that can occur when deleting a workspace member. */
export enum DeleteWorkspaceMemberError {
  MembershipNotFound = 'MEMBERSHIP_NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

/** Represents the input for deleting a workspace member. */
export type DeleteWorkspaceMemberInput = {
  membershipId: Scalars['UUID']['input'];
};

/** Represents the result of deleting a workspace member. */
export type DeleteWorkspaceMemberResult = {
  __typename?: 'DeleteWorkspaceMemberResult';
  errors: Array<DeleteWorkspaceMemberError>;
  success: Scalars['Boolean']['output'];
};

/** Represents the result of deleting a workspace. */
export type DeleteWorkspaceResult = {
  __typename?: 'DeleteWorkspaceResult';
  errors: Array<DeleteWorkspaceError>;
  success: Scalars['Boolean']['output'];
};

export enum DenyAccessmodAccessRequestError {
  Invalid = 'INVALID'
}

export type DenyAccessmodAccessRequestInput = {
  id: Scalars['String']['input'];
};

export type DenyAccessmodAccessRequestResult = {
  __typename?: 'DenyAccessmodAccessRequestResult';
  errors: Array<DenyAccessmodAccessRequestError>;
  success: Scalars['Boolean']['output'];
};

/** The DisableTwoFactorError enum represents the possible errors that can occur during the disableTwoFactor mutation. */
export enum DisableTwoFactorError {
  InvalidOtp = 'INVALID_OTP',
  NotEnabled = 'NOT_ENABLED'
}

/** The DisableTwoFactorInput type represents the input for the disableTwoFactor mutation. */
export type DisableTwoFactorInput = {
  token: Scalars['String']['input'];
};

/** The DisableTwoFactorResult type represents the result of the disableTwoFactor mutation. */
export type DisableTwoFactorResult = {
  __typename?: 'DisableTwoFactorResult';
  errors?: Maybe<Array<DisableTwoFactorError>>;
  success: Scalars['Boolean']['output'];
};

export enum DuplicateWorkspaceError {
  /** The user already has a duplication queued or running. */
  CopyAlreadyRunning = 'COPY_ALREADY_RUNNING',
  /** The workspace database has open connections, so it cannot be copied. */
  DatabaseInUse = 'DATABASE_IN_USE',
  InvalidCountry = 'INVALID_COUNTRY',
  /** The name is blank or longer than 255 characters. */
  InvalidName = 'INVALID_NAME',
  PermissionDenied = 'PERMISSION_DENIED',
  WorkspacesLimitReached = 'WORKSPACES_LIMIT_REACHED',
  WorkspaceNotFound = 'WORKSPACE_NOT_FOUND'
}

export type DuplicateWorkspaceInput = {
  /** Copy every version of each dataset instead of only the latest one. */
  allDatasetVersions?: InputMaybe<Scalars['Boolean']['input']>;
  /** Countries of the new workspace. Omitted, the source workspace's are kept. */
  countries?: InputMaybe<Array<CountryInput>>;
  includeConnectionSecrets: Scalars['Boolean']['input'];
  name: Scalars['String']['input'];
  resources: Array<WorkspaceCopyResource>;
  workspaceSlug: Scalars['String']['input'];
};

export type DuplicateWorkspaceResult = {
  __typename?: 'DuplicateWorkspaceResult';
  errors: Array<DuplicateWorkspaceError>;
  run?: Maybe<WorkspaceCopyRun>;
  success: Scalars['Boolean']['output'];
};

/** Represents the error message for a web app file edit. */
export enum EditWebappFileError {
  BinaryFile = 'BINARY_FILE',
  FileTooLarge = 'FILE_TOO_LARGE',
  NoChange = 'NO_CHANGE',
  PathNotFound = 'PATH_NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED',
  SaveFailed = 'SAVE_FAILED',
  StringNotFound = 'STRING_NOT_FOUND',
  StringNotUnique = 'STRING_NOT_UNIQUE',
  TypeMismatch = 'TYPE_MISMATCH',
  WebappsNotConfigured = 'WEBAPPS_NOT_CONFIGURED',
  WebappNotFound = 'WEBAPP_NOT_FOUND'
}

/**
 * Input for a string find/replace edit on a single webapp file.
 *
 * Changes part of an existing TEXT file without resending its whole content. `oldString` must
 * match exactly; unless `replaceAll` is true it must match exactly once.
 */
export type EditWebappFileInput = {
  id: Scalars['UUID']['input'];
  newString: Scalars['String']['input'];
  oldString: Scalars['String']['input'];
  path: Scalars['String']['input'];
  replaceAll?: InputMaybe<Scalars['Boolean']['input']>;
};

/** Represents the result of editing a web app file. */
export type EditWebappFileResult = {
  __typename?: 'EditWebappFileResult';
  errors: Array<EditWebappFileError>;
  success: Scalars['Boolean']['output'];
  webapp?: Maybe<Webapp>;
};

/** The EnableTwoFactorError enum represents the possible errors that can occur during the enableTwoFactor mutation. */
export enum EnableTwoFactorError {
  AlreadyEnabled = 'ALREADY_ENABLED',
  EmailMismatch = 'EMAIL_MISMATCH'
}

/** The EnableTwoFactorInput type represents the input for the enableTwoFactor mutation. */
export type EnableTwoFactorInput = {
  email?: InputMaybe<Scalars['String']['input']>;
};

/** The EnableTwoFactorResult type represents the result of the enableTwoFactor mutation. */
export type EnableTwoFactorResult = {
  __typename?: 'EnableTwoFactorResult';
  errors?: Maybe<Array<EnableTwoFactorError>>;
  success: Scalars['Boolean']['output'];
  verified?: Maybe<Scalars['Boolean']['output']>;
};

/** Possible errors when executing a SQL query against the workspace database. */
export enum ExecuteSqlError {
  /** The `after` cursor is forged, or was built for another query or ordering. */
  InvalidCursor = 'INVALID_CURSOR',
  /**
   * An `orderBy` entry names a column the result does not have, or one that is ambiguous,
   * or a cursor was sent without the `orderBy` it was built for.
   */
  InvalidOrderBy = 'INVALID_ORDER_BY',
  /**
   * The pagination arguments contradict each other, are out of range, or were sent for a
   * statement that cannot be paginated (e.g. an EXPLAIN).
   */
  InvalidPagination = 'INVALID_PAGINATION',
  InvalidParameters = 'INVALID_PARAMETERS',
  /** More than one SQL statement was submitted; only a single statement is allowed. */
  MultipleStatements = 'MULTIPLE_STATEMENTS',
  /** The user is not allowed to run queries against this workspace database. */
  PermissionDenied = 'PERMISSION_DENIED',
  /** The query could not be executed (e.g. invalid SQL or a disallowed operation). */
  QueryError = 'QUERY_ERROR',
  /** The query was cancelled because it exceeded the statement timeout. */
  QueryTimeout = 'QUERY_TIMEOUT',
  SavedQueryNotFound = 'SAVED_QUERY_NOT_FOUND',
  TemplateError = 'TEMPLATE_ERROR'
}

/** The origin of a SQL query, recorded for auditing and to build a per-user query history. */
export enum ExecuteSqlOrigin {
  /** The query originates from the Data Studio frontend. */
  DataStudio = 'DATA_STUDIO',
  /** The client did not identify where the query comes from. */
  Other = 'OTHER'
}

/** Represents the result of executing a SQL query against the workspace database. */
export type ExecuteSqlResult = {
  __typename?: 'ExecuteSQLResult';
  /** The names of the columns returned by the query. */
  columns?: Maybe<Array<Scalars['String']['output']>>;
  /** The server-side execution time of the query, in milliseconds. */
  durationMs?: Maybe<Scalars['Int']['output']>;
  /** The underlying database error message, when the query failed. */
  errorMessage?: Maybe<Scalars['String']['output']>;
  /** The errors that occurred while executing the query. */
  errors: Array<ExecuteSqlError>;
  /** Where this result sits in the full result set. Null only when the query failed. */
  pageInfo?: Maybe<QueryResultPageInfo>;
  /** The number of rows returned by the query (after any truncation). */
  rowCount?: Maybe<Scalars['Int']['output']>;
  /** The rows returned by the query, each one a JSON object keyed by column name. */
  rows?: Maybe<Array<Scalars['JSON']['output']>>;
  /** Indicates whether the query executed successfully. */
  success: Scalars['Boolean']['output'];
  /**
   * Whether more rows exist than were returned. Same value as `pageInfo.hasNextPage`.
   * @deprecated Use pageInfo.hasNextPage.
   */
  truncated?: Maybe<Scalars['Boolean']['output']>;
};

/**
 * Input for executing a saved query.
 *
 * Three options:
 * 1. Pagination with offset/limit by sending `page`
 * 2. Pagination with cursor by sending `after` (forward) or `before` (backward)
 * 3. No pagination: runs the query as saved, capped to `perPage` rows
 *
 * Note: `orderBy` alone returns the first page of both pagination methods.
 */
export type ExecuteSavedQueryInput = {
  /** The `endCursor` of the previous page. Requires the `orderBy` it was built for. */
  after?: InputMaybe<Scalars['String']['input']>;
  /** The `startCursor` of the next page: returns the `perPage` rows before it. Requires the `orderBy` it was built for and cannot be combined with `after`. */
  before?: InputMaybe<Scalars['String']['input']>;
  /** Also count the total number of rows, not available with a cursor. Note that this adds the cost of a second scan of the query. */
  includeTotalItems?: InputMaybe<Scalars['Boolean']['input']>;
  /** @deprecated Use perPage. */
  maxRows?: InputMaybe<Scalars['Int']['input']>;
  /**
   * Sorts the result, overriding any ORDER BY of the query itself. For cursor pagination,
   * sort on non-nullable columns and end with a unique one.
   */
  orderBy?: InputMaybe<Array<QueryResultOrderBy>>;
  /** The 1-based page to return. Cannot be combined with a cursor. */
  page?: InputMaybe<Scalars['Int']['input']>;
  /** Parameter values for the saved query, supplied as a name-to-value map. */
  parameters?: InputMaybe<Scalars['JSON']['input']>;
  /** The number of rows per page; defaults to 50 and is capped to a server-side hard limit. Ignored for an EXPLAIN. */
  perPage?: InputMaybe<Scalars['Int']['input']>;
  slug: Scalars['String']['input'];
};

/** Represents an external collaborator who has workspace access but no organization membership. */
export type ExternalCollaborator = OrganizationMember & {
  __typename?: 'ExternalCollaborator';
  createdAt: Scalars['DateTime']['output'];
  id: Scalars['UUID']['output'];
  user: User;
  workspaceMemberships: Array<WorkspaceMembership>;
};

/** Represents a page of external collaborators. */
export type ExternalCollaboratorPage = {
  __typename?: 'ExternalCollaboratorPage';
  items: Array<ExternalCollaborator>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

/** The FeatureFlag type represents a feature flag in the system. */
export type FeatureFlag = {
  __typename?: 'FeatureFlag';
  /** The code of the feature flag. */
  code: Scalars['String']['output'];
  /**
   * The configuration of the feature flag (deprecated).
   * @deprecated This field is deprecated and will be removed in the next version. In the meantime it always returns an empty object.
   */
  config: Scalars['JSON']['output'];
};

export type File = {
  __typename?: 'File';
  key: Scalars['String']['output'];
  name: Scalars['String']['output'];
  path: Scalars['String']['output'];
  size?: Maybe<Scalars['BigInt']['output']>;
  type: FileType;
  /** @deprecated Use updatedAt instead */
  updated?: Maybe<Scalars['DateTime']['output']>;
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
};

/** How the `content` field of a FileNode (or WebappFileInput) is encoded over the wire. */
export enum FileEncoding {
  Base64 = 'BASE64',
  Text = 'TEXT'
}

/** Represents a file or directory node in a flattened structure. */
export type FileNode = {
  __typename?: 'FileNode';
  autoSelect: Scalars['Boolean']['output'];
  content?: Maybe<Scalars['String']['output']>;
  encoding?: Maybe<FileEncoding>;
  id: Scalars['String']['output'];
  language?: Maybe<Scalars['String']['output']>;
  lineCount?: Maybe<Scalars['Int']['output']>;
  name: Scalars['String']['output'];
  parentId?: Maybe<Scalars['String']['output']>;
  path: Scalars['String']['output'];
  size?: Maybe<Scalars['Int']['output']>;
  tooLarge?: Maybe<Scalars['Boolean']['output']>;
  type: FileType;
};

export type FileResult = SearchResult & {
  __typename?: 'FileResult';
  file: File;
  score: Scalars['Float']['output'];
  workspace: Workspace;
};

export type FileResultPage = {
  __typename?: 'FileResultPage';
  items: Array<FileResult>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

/** Statuses that can occur when generating file sample */
export enum FileSampleStatus {
  Failed = 'FAILED',
  Finished = 'FINISHED',
  Processing = 'PROCESSING'
}

export enum FileType {
  Directory = 'directory',
  File = 'file'
}

/** GCS connection object */
export type GcsConnection = Connection & {
  __typename?: 'GCSConnection';
  createdAt: Scalars['DateTime']['output'];
  description?: Maybe<Scalars['String']['output']>;
  fields: Array<ConnectionField>;
  id: Scalars['String']['output'];
  name: Scalars['String']['output'];
  permissions: ConnectionPermissions;
  slug: Scalars['String']['output'];
  type: ConnectionType;
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  user?: Maybe<User>;
};

/** The GenerateChallengeError enum represents the possible errors that can occur during the generateChallenge mutation. */
export enum GenerateChallengeError {
  ChallengeError = 'CHALLENGE_ERROR',
  DeviceNotFound = 'DEVICE_NOT_FOUND'
}

/** The GenerateChallengeResult type represents the result of the generateChallenge mutation. */
export type GenerateChallengeResult = {
  __typename?: 'GenerateChallengeResult';
  errors?: Maybe<Array<GenerateChallengeError>>;
  success: Scalars['Boolean']['output'];
};

export enum GenerateConnectionProxyTokenError {
  ConnectionNotFound = 'CONNECTION_NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED',
  ProxyNotEnabled = 'PROXY_NOT_ENABLED'
}

export type GenerateConnectionProxyTokenInput = {
  connectionSlug: Scalars['String']['input'];
  workspaceSlug: Scalars['String']['input'];
};

export type GenerateConnectionProxyTokenResult = {
  __typename?: 'GenerateConnectionProxyTokenResult';
  errors: Array<GenerateConnectionProxyTokenError>;
  expiresAt?: Maybe<Scalars['DateTime']['output']>;
  success: Scalars['Boolean']['output'];
  token?: Maybe<Scalars['String']['output']>;
  url?: Maybe<Scalars['String']['output']>;
};

/** Input for creating un upload link for the file */
export type GenerateDatasetUploadUrlInput = {
  contentType: Scalars['String']['input'];
  uri: Scalars['String']['input'];
  versionId: Scalars['ID']['input'];
};

/** Result of creating an upload url */
export type GenerateDatasetUploadUrlResult = {
  __typename?: 'GenerateDatasetUploadUrlResult';
  errors: Array<CreateDatasetVersionFileError>;
  headers?: Maybe<Scalars['JSON']['output']>;
  success: Scalars['Boolean']['output'];
  uploadUrl?: Maybe<Scalars['String']['output']>;
};

/** Possible errors when generating a new database password. */
export enum GenerateNewDatabasePasswordError {
  /** The database was not found. */
  NotFound = 'NOT_FOUND',
  /** The user does not have permission to generate a new password. */
  PermissionDenied = 'PERMISSION_DENIED'
}

/** Input for generating a new database password. */
export type GenerateNewDatabasePasswordInput = {
  /** The slug of the workspace. */
  workspaceSlug: Scalars['String']['input'];
};

/** The result of generating a new database password. */
export type GenerateNewDatabasePasswordResult = {
  __typename?: 'GenerateNewDatabasePasswordResult';
  /** The errors that occurred during password generation. */
  errors: Array<GenerateNewDatabasePasswordError>;
  /** Indicates if the password generation was successful. */
  success: Scalars['Boolean']['output'];
  /** The workspace associated with the generated password. */
  workspace?: Maybe<Workspace>;
};

export enum GeneratePipelineWebhookUrlError {
  PermissionDenied = 'PERMISSION_DENIED',
  PipelineNotFound = 'PIPELINE_NOT_FOUND',
  WebhookNotEnabled = 'WEBHOOK_NOT_ENABLED'
}

export type GeneratePipelineWebhookUrlInput = {
  id: Scalars['UUID']['input'];
};

export type GeneratePipelineWebhookUrlResult = {
  __typename?: 'GeneratePipelineWebhookUrlResult';
  errors: Array<GeneratePipelineWebhookUrlError>;
  pipeline?: Maybe<Pipeline>;
  success: Scalars['Boolean']['output'];
};

/** Represents the error types for generating a workspace token. */
export enum GenerateWorkspaceTokenError {
  PermissionDenied = 'PERMISSION_DENIED',
  WorkspaceNotFound = 'WORKSPACE_NOT_FOUND'
}

/** Represents the input for generating a workspace token. */
export type GenerateWorkspaceTokenInput = {
  slug: Scalars['String']['input'];
};

/** Represents the result of generating a workspace token. */
export type GenerateWorkspaceTokenResult = {
  __typename?: 'GenerateWorkspaceTokenResult';
  errors: Array<GenerateWorkspaceTokenError>;
  success: Scalars['Boolean']['output'];
  token?: Maybe<Scalars['String']['output']>;
};

/** Represents a generic output of a pipeline run. */
export type GenericOutput = {
  __typename?: 'GenericOutput';
  name?: Maybe<Scalars['String']['output']>;
  type: Scalars['String']['output'];
  uri: Scalars['String']['output'];
};

export type GitSource = {
  __typename?: 'GitSource';
  publishedVersion?: Maybe<Scalars['String']['output']>;
  repository: Scalars['String']['output'];
  repositoryUrl: Scalars['String']['output'];
};

export enum GlobFilesError {
  InvalidPath = 'INVALID_PATH',
  NotFound = 'NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

export type GlobFilesResult = {
  __typename?: 'GlobFilesResult';
  errors: Array<GlobFilesError>;
  notice?: Maybe<Scalars['String']['output']>;
  /** Matching paths, sorted, at most 100. */
  paths?: Maybe<Array<Scalars['String']['output']>>;
  success: Scalars['Boolean']['output'];
  /** True when more paths match than were returned. */
  truncated?: Maybe<Scalars['Boolean']['output']>;
};

/** IASO connection object */
export type IasoConnection = Connection & {
  __typename?: 'IASOConnection';
  createdAt: Scalars['DateTime']['output'];
  description?: Maybe<Scalars['String']['output']>;
  fields: Array<ConnectionField>;
  id: Scalars['String']['output'];
  name: Scalars['String']['output'];
  permissions: ConnectionPermissions;
  queryMetadata: IasoQueryResultPage;
  slug: Scalars['String']['output'];
  type: ConnectionType;
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  user?: Maybe<User>;
};


/** IASO connection object */
export type IasoConnectionQueryMetadataArgs = {
  filters?: InputMaybe<Array<IasoQueryFilterInput>>;
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
  search?: InputMaybe<Scalars['String']['input']>;
  type: IasoMetadataType;
};

/** IASO connection error */
export enum IasoConnectionError {
  RequestError = 'REQUEST_ERROR',
  UnknownError = 'UNKNOWN_ERROR'
}

/** IASO metadata item */
export type IasoMetadataItem = {
  __typename?: 'IASOMetadataItem';
  id?: Maybe<Scalars['Int']['output']>;
  label: Scalars['String']['output'];
};

/** Enum representing the type for IASO metadata item. */
export enum IasoMetadataType {
  IasoForms = 'IASO_FORMS',
  IasoOrgUnits = 'IASO_ORG_UNITS',
  IasoProjects = 'IASO_PROJECTS'
}

export type IasoQueryFilterInput = {
  type: Scalars['String']['input'];
  value: Array<InputMaybe<Scalars['Int']['input']>>;
};

/** IASO metadata query result */
export type IasoQueryResultPage = {
  __typename?: 'IASOQueryResultPage';
  error?: Maybe<IasoConnectionError>;
  items?: Maybe<Array<IasoMetadataItem>>;
  pageNumber: Scalars['Int']['output'];
  success: Scalars['Boolean']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

export type IframeSource = {
  __typename?: 'IframeSource';
  url: Scalars['String']['output'];
};

/** Iframe webapp source. */
export type IframeSourceInput = {
  url: Scalars['String']['input'];
};

/** The InviteOrganizationMemberError enum represents the possible errors that can occur during the inviteOrganizationMember mutation. */
export enum InviteOrganizationMemberError {
  /** Indicates that the user is already a member of the organization. */
  AlreadyMember = 'ALREADY_MEMBER',
  /** Indicates that accounts cannot be created with this email domain. */
  EmailDomainNotAllowed = 'EMAIL_DOMAIN_NOT_ALLOWED',
  /** Indicates that the provided language is not supported. */
  InvalidLanguage = 'INVALID_LANGUAGE',
  /** Indicates that the organization was not found. */
  OrganizationNotFound = 'ORGANIZATION_NOT_FOUND',
  /** Indicates that the user does not have permission to invite members to the organization. */
  PermissionDenied = 'PERMISSION_DENIED',
  /** Indicates that the organization has reached its user limit (SaaS only). */
  UsersLimitReached = 'USERS_LIMIT_REACHED',
  /** Indicates that one or more workspaces were not found. */
  WorkspaceNotFound = 'WORKSPACE_NOT_FOUND'
}

/** The InviteOrganizationMemberInput type represents the input for the inviteOrganizationMember mutation. */
export type InviteOrganizationMemberInput = {
  /** The language of the invitation email for users without an account. Defaults to the inviter's language. */
  language?: InputMaybe<Scalars['String']['input']>;
  /** The unique identifier of the organization. */
  organizationId: Scalars['UUID']['input'];
  /** The role of the user in the organization. */
  organizationRole: OrganizationMembershipRole;
  /** The email address of the user to invite to the organization. */
  userEmail: Scalars['String']['input'];
  /** The list of workspaces to invite the user to. */
  workspaceInvitations: Array<WorkspaceInvitationInput>;
};

/** The InviteOrganizationMemberResult type represents the result of the inviteOrganizationMember mutation. */
export type InviteOrganizationMemberResult = {
  __typename?: 'InviteOrganizationMemberResult';
  /** The list of errors that occurred during the inviteOrganizationMember mutation. */
  errors: Array<InviteOrganizationMemberError>;
  /** Indicates whether the inviteOrganizationMember mutation was successful. */
  success: Scalars['Boolean']['output'];
};

/** Represents the input for inviting a member to a workspace. */
export type InviteWorkspaceMemberInput = {
  language?: InputMaybe<Scalars['String']['input']>;
  role: WorkspaceMembershipRole;
  userEmail: Scalars['String']['input'];
  workspaceSlug: Scalars['String']['input'];
};

/** Represents the result of inviting a member to a workspace. */
export type InviteWorkspaceMemberResult = {
  __typename?: 'InviteWorkspaceMemberResult';
  errors: Array<InviteWorkspaceMembershipError>;
  success: Scalars['Boolean']['output'];
  workspaceMembership?: Maybe<WorkspaceMembership>;
};

/** Enum representing the possible errors that can occur when inviting a user to a workspace. */
export enum InviteWorkspaceMembershipError {
  AlreadyExists = 'ALREADY_EXISTS',
  EmailDomainNotAllowed = 'EMAIL_DOMAIN_NOT_ALLOWED',
  InvalidLanguage = 'INVALID_LANGUAGE',
  PermissionDenied = 'PERMISSION_DENIED',
  UserNotFound = 'USER_NOT_FOUND',
  WorkspaceNotFound = 'WORKSPACE_NOT_FOUND'
}

/** Represents the error types for issuing a workspace token. */
export enum IssueWorkspaceTokenError {
  AuthUnauthenticated = 'AUTH_UNAUTHENTICATED',
  ClockError = 'CLOCK_ERROR',
  ConfigMissingPrivateKey = 'CONFIG_MISSING_PRIVATE_KEY',
  InputInvalid = 'INPUT_INVALID',
  MembershipRequired = 'MEMBERSHIP_REQUIRED',
  RoleUnresolved = 'ROLE_UNRESOLVED',
  WorkspaceNotFound = 'WORKSPACE_NOT_FOUND'
}

/** Represents the input for issuing a workspace JWT token. */
export type IssueWorkspaceTokenInput = {
  workspaceId?: InputMaybe<Scalars['UUID']['input']>;
  workspaceSlug?: InputMaybe<Scalars['String']['input']>;
};

/** Represents the result of issuing a workspace JWT token. */
export type IssueWorkspaceTokenPayload = {
  __typename?: 'IssueWorkspaceTokenPayload';
  errors: Array<IssueWorkspaceTokenError>;
  expiresAt?: Maybe<Scalars['DateTime']['output']>;
  role?: Maybe<WorkspaceMembershipRole>;
  success: Scalars['Boolean']['output'];
  token?: Maybe<Scalars['String']['output']>;
  workspace?: Maybe<WorkspaceRef>;
};

/** Represents the error types for joining a workspace. */
export enum JoinWorkspaceError {
  AlreadyAccepted = 'ALREADY_ACCEPTED',
  AlreadyExists = 'ALREADY_EXISTS',
  InvitationNotFound = 'INVITATION_NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

/** Represents the input for joining a workspace. */
export type JoinWorkspaceInput = {
  invitationId: Scalars['UUID']['input'];
};

/** Represents the result of joining a workspace. */
export type JoinWorkspaceResult = {
  __typename?: 'JoinWorkspaceResult';
  errors: Array<JoinWorkspaceError>;
  invitation?: Maybe<WorkspaceInvitation>;
  success: Scalars['Boolean']['output'];
  workspace?: Maybe<Workspace>;
};

export enum LaunchAccessmodAnalysisError {
  LaunchFailed = 'LAUNCH_FAILED'
}

export type LaunchAccessmodAnalysisInput = {
  id: Scalars['String']['input'];
};

export type LaunchAccessmodAnalysisResult = {
  __typename?: 'LaunchAccessmodAnalysisResult';
  analysis?: Maybe<AccessmodAnalysis>;
  errors: Array<LaunchAccessmodAnalysisError>;
  success: Scalars['Boolean']['output'];
};

export enum LaunchNotebookServerError {
  NotFound = 'NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

export type LaunchNotebookServerInput = {
  workspaceSlug: Scalars['String']['input'];
};

export type LaunchNotebookServerResult = {
  __typename?: 'LaunchNotebookServerResult';
  errors: Array<LaunchNotebookServerError>;
  server?: Maybe<NotebookServer>;
  success: Scalars['Boolean']['output'];
};

/** Errors that can occur when linking a dataset with a workspace. */
export enum LinkDatasetError {
  AlreadyLinked = 'ALREADY_LINKED',
  DatasetNotFound = 'DATASET_NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED',
  WorkspaceNotFound = 'WORKSPACE_NOT_FOUND'
}

/** Input for linking a dataset with a workspace. */
export type LinkDatasetInput = {
  datasetId: Scalars['ID']['input'];
  workspaceSlug: Scalars['String']['input'];
};

/** Result of linking a dataset with a workspace. */
export type LinkDatasetResult = {
  __typename?: 'LinkDatasetResult';
  errors: Array<LinkDatasetError>;
  link?: Maybe<DatasetLink>;
  success: Scalars['Boolean']['output'];
};

export enum LinkedObjectType {
  Pipeline = 'Pipeline',
  StaticWebapp = 'StaticWebapp'
}

/** Represents the input for logging a pipeline message. */
export type LogPipelineMessageInput = {
  message: Scalars['String']['input'];
  priority: MessagePriority;
};

/** Represents the result of logging a pipeline message. */
export type LogPipelineMessageResult = {
  __typename?: 'LogPipelineMessageResult';
  errors: Array<PipelineError>;
  success: Scalars['Boolean']['output'];
};

/** The LoginError enum represents the possible errors that can occur during the login process. */
export enum LoginError {
  /** Indicates that the provided credentials are invalid. */
  InvalidCredentials = 'INVALID_CREDENTIALS',
  /** Indicates that the provided OTP is invalid. */
  InvalidOtp = 'INVALID_OTP',
  /** Indicates that an OTP (one-time password) is required for login. */
  OtpRequired = 'OTP_REQUIRED',
  /** Indicates that too many logins failed for this email; retry later. */
  TooManyAttempts = 'TOO_MANY_ATTEMPTS'
}

/** The LoginInput type represents the input for the login mutation. */
export type LoginInput = {
  /** The email address of the user. */
  email: Scalars['String']['input'];
  /** The password of the user. */
  password: Scalars['String']['input'];
  /** The token for two-factor authentication. */
  token?: InputMaybe<Scalars['String']['input']>;
};

/** The LoginResult type represents the result of the login mutation. */
export type LoginResult = {
  __typename?: 'LoginResult';
  /** The list of errors that occurred during the login process. */
  errors?: Maybe<Array<LoginError>>;
  /** Indicates whether the login was successful. */
  success: Scalars['Boolean']['output'];
};

/** The LogoutResult type represents the result of the logout mutation. */
export type LogoutResult = {
  __typename?: 'LogoutResult';
  /** Indicates whether the logout was successful. */
  success: Scalars['Boolean']['output'];
};

/**
 * An authorization request awaiting the user's consent, used to render the same
 * permission editor on the consent screen as in the account settings.
 */
export type McpAuthorizationRequest = {
  __typename?: 'MCPAuthorizationRequest';
  clientName: Scalars['String']['output'];
  connection?: Maybe<McpConnection>;
  tools: Array<McpTool>;
};

/**
 * What a given MCP client may do on behalf of the current user. Editable at any
 * time: narrowing a connection takes effect on its next call, without the client
 * having to authorize again.
 */
export type McpConnection = {
  __typename?: 'MCPConnection';
  createdAt: Scalars['DateTime']['output'];
  id: Scalars['UUID']['output'];
  lastUsedAt?: Maybe<Scalars['DateTime']['output']>;
  name: Scalars['String']['output'];
  organizations: Array<Organization>;
  tools: Array<Scalars['String']['output']>;
  workspaces: Array<Workspace>;
};

/** A family of OpenHEXA resources an MCP connection can be granted access to. */
export enum McpResource {
  Connections = 'CONNECTIONS',
  Databases = 'DATABASES',
  Datasets = 'DATASETS',
  Files = 'FILES',
  Pipelines = 'PIPELINES',
  SavedQueries = 'SAVED_QUERIES',
  Templates = 'TEMPLATES',
  Webapps = 'WEBAPPS',
  Workspaces = 'WORKSPACES'
}

export type McpTool = {
  __typename?: 'MCPTool';
  description: Scalars['String']['output'];
  name: Scalars['String']['output'];
  resource?: Maybe<McpResource>;
  /** True when calling it changes something. Display only — grants name tools. */
  write: Scalars['Boolean']['output'];
};

/** The Me type represents the currently authenticated user. */
export type Me = {
  __typename?: 'Me';
  /** The feature flags assigned to the currently authenticated user. */
  features: Array<FeatureFlag>;
  hasTwoFactorEnabled: Scalars['Boolean']['output'];
  /** The permissions assigned to the currently authenticated user. */
  permissions: MePermissions;
  /** Indicates that the user is logged in but must still enter their two-factor code (e.g. after an SSO login), or set up two-factor authentication if it is required for them (hasTwoFactorEnabled is then false). */
  twoFactorPending: Scalars['Boolean']['output'];
  /** The user object representing the currently authenticated user. */
  user?: Maybe<User>;
};

/** The MePermissions type represents the permissions of the currently authenticated user. */
export type MePermissions = {
  __typename?: 'MePermissions';
  /** Indicates whether the user has permission to access the admin panel. */
  adminPanel: Scalars['Boolean']['output'];
  createAccessmodProject: Scalars['Boolean']['output'];
  /** Indicates whether the user has permission to create a team. */
  createTeam: Scalars['Boolean']['output'];
  manageAccessmodAccessRequests: Scalars['Boolean']['output'];
  /** Indicates whether the user has superuser privileges. */
  superUser: Scalars['Boolean']['output'];
};

/** The Membership type represents a membership of a user in a team. */
export type Membership = {
  __typename?: 'Membership';
  /** The date when the membership was created. */
  createdAt: Scalars['DateTime']['output'];
  /** The unique identifier of the membership. */
  id: Scalars['UUID']['output'];
  /** The permissions assigned to the membership. */
  permissions: MembershipPermissions;
  /** The role of the user in the team. */
  role: MembershipRole;
  /** The team associated with the membership. */
  team: Team;
  /** The date when the membership was last updated. */
  updatedAt: Scalars['DateTime']['output'];
  /** The user associated with the membership. */
  user: User;
};

/** The MembershipPage type represents a paginated list of memberships. */
export type MembershipPage = {
  __typename?: 'MembershipPage';
  /** The list of memberships on the current page. */
  items: Array<Membership>;
  /** The current page number. */
  pageNumber: Scalars['Int']['output'];
  /** The total number of items. */
  totalItems: Scalars['Int']['output'];
  /** The total number of pages. */
  totalPages: Scalars['Int']['output'];
};

/** The MembershipPermissions type represents the permissions of a membership. */
export type MembershipPermissions = {
  __typename?: 'MembershipPermissions';
  /** Indicates whether the user has permission to delete the membership. */
  delete: Scalars['Boolean']['output'];
  /** Indicates whether the user has permission to update the membership. */
  update: Scalars['Boolean']['output'];
};

/** The MembershipRole enum represents the role of a user in a team. */
export enum MembershipRole {
  /** Indicates that the user is an admin of the team. */
  Admin = 'ADMIN',
  /** Indicates that the user is a regular member of the team. */
  Regular = 'REGULAR'
}

/** An enumeration representing the priority levels of a message. */
export enum MessagePriority {
  Critical = 'CRITICAL',
  Debug = 'DEBUG',
  Error = 'ERROR',
  Info = 'INFO',
  Warning = 'WARNING'
}

/** Generic metadata attribute */
export type MetadataAttribute = {
  __typename?: 'MetadataAttribute';
  createdAt: Scalars['DateTime']['output'];
  createdBy?: Maybe<User>;
  id: Scalars['UUID']['output'];
  key: Scalars['String']['output'];
  label?: Maybe<Scalars['String']['output']>;
  system: Scalars['Boolean']['output'];
  updatedAt: Scalars['DateTime']['output'];
  updatedBy?: Maybe<User>;
  value?: Maybe<Scalars['JSON']['output']>;
};

/** Interface for type implementing metadata */
export type MetadataObject = {
  attributes: Array<MetadataAttribute>;
  targetId: Scalars['OpaqueID']['output'];
};

export type Mutation = {
  __typename?: 'Mutation';
  /** Adds an output to a pipeline. */
  addPipelineOutput: AddPipelineOutputResult;
  /** Adds a recipient to a pipeline. */
  addPipelineRecipient: AddPipelineRecipientResult;
  addToFavorites: AddToFavoritesResult;
  addWebappToShortcuts: AddWebappToShortcutsResult;
  approveAccessmodAccessRequest: ApproveAccessmodAccessRequestResult;
  archiveWorkspace: ArchiveWorkspaceResult;
  authorizeMCPConnection: AuthorizeMcpConnectionResult;
  convertExternalCollaboratorToMember: ConvertExternalCollaboratorToMemberResult;
  createAccessmodAccessibilityAnalysis: CreateAccessmodAccessibilityAnalysisResult;
  createAccessmodFile: CreateAccessmodFileResult;
  createAccessmodFileset: CreateAccessmodFilesetResult;
  createAccessmodProject: CreateAccessmodProjectResult;
  createAccessmodProjectMember: CreateAccessmodProjectMemberResult;
  createAccessmodZonalStatistics: CreateAccessmodZonalStatisticsResult;
  createAssistantConversation: CreateAssistantConversationResult;
  /** Create a folder in a workspace's bucket. */
  createBucketFolder: CreateBucketFolderResult;
  createConnection: CreateConnectionResult;
  /** Create a new dataset. */
  createDataset: CreateDatasetResult;
  /** Create a new dataset version. */
  createDatasetVersion: CreateDatasetVersionResult;
  /** Create a new file in a dataset version. */
  createDatasetVersionFile: CreateDatasetVersionFileResult;
  createMembership: CreateMembershipResult;
  createOrganization: CreateOrganizationResult;
  /** Creates a new pipeline. */
  createPipeline: CreatePipelineResult;
  createPipelineFromTemplateVersion: CreatePipelineFromTemplateVersionResult;
  /** Creates a new pipeline template version. */
  createPipelineTemplateVersion: CreatePipelineTemplateVersionResult;
  /** Creates a new saved query in a workspace. */
  createSavedQuery: CreateSavedQueryResult;
  createSelfHostedOrganization: CreateOrganizationResult;
  createTeam: CreateTeamResult;
  createWebapp: CreateWebappResult;
  createWorkspace: CreateWorkspaceResult;
  declineWorkspaceInvitation: DeclineWorkspaceInvitationResult;
  deleteAccessmodAnalysis: DeleteAccessmodAnalysisResult;
  deleteAccessmodFileset: DeleteAccessmodFilesetResult;
  deleteAccessmodProject: DeleteAccessmodProjectResult;
  deleteAccessmodProjectMember: DeleteAccessmodProjectMemberResult;
  /** Delete an object from a workspace's bucket. */
  deleteBucketObject: DeleteBucketObjectResult;
  deleteConnection: DeleteConnectionResult;
  /** Delete a dataset. */
  deleteDataset: DeleteDatasetResult;
  /** Delete a dataset link. */
  deleteDatasetLink: DeleteDatasetLinkResult;
  /** Delete a dataset version. */
  deleteDatasetVersion: DeleteDatasetVersionResult;
  deleteExternalCollaborator: DeleteExternalCollaboratorResult;
  deleteMembership: DeleteMembershipResult;
  /** Delete an metadata attribute from an object instance */
  deleteMetadataAttribute: DeleteMetadataAttributeResult;
  deleteOrganization: DeleteOrganizationResult;
  deleteOrganizationInvitation: DeleteOrganizationInvitationResult;
  deleteOrganizationMember: DeleteOrganizationMemberResult;
  /** Deletes a pipeline. */
  deletePipeline: DeletePipelineResult;
  /** Deletes a pipeline recipient. */
  deletePipelineRecipient: DeletePipelineRecipientResult;
  /** Deletes a pipeline template. */
  deletePipelineTemplate: DeletePipelineTemplateResult;
  /** Deletes a pipeline version. */
  deletePipelineVersion: DeletePipelineVersionResult;
  /** Deletes a saved query. */
  deleteSavedQuery: DeleteSavedQueryResult;
  deleteTeam: DeleteTeamResult;
  /** Deletes a template version. */
  deleteTemplateVersion: DeleteTemplateVersionResult;
  deleteWebapp: DeleteWebappResult;
  deleteWorkspace: DeleteWorkspaceResult;
  deleteWorkspaceDatabaseTable?: Maybe<DeleteWorkspaceDatabaseTableResult>;
  deleteWorkspaceInvitation: DeleteWorkspaceInvitationResult;
  deleteWorkspaceMember: DeleteWorkspaceMemberResult;
  denyAccessmodAccessRequest: DenyAccessmodAccessRequestResult;
  /** Disables two-factor authentication for the currently authenticated user. */
  disableTwoFactor: DisableTwoFactorResult;
  duplicateWorkspace: DuplicateWorkspaceResult;
  editWebappFile: EditWebappFileResult;
  /** Enables two-factor authentication for the currently authenticated user. */
  enableTwoFactor: EnableTwoFactorResult;
  /** Generates a challenge for two-factor authentication. */
  generateChallenge: GenerateChallengeResult;
  generateConnectionProxyToken: GenerateConnectionProxyTokenResult;
  /** Create dataset version file upload url. */
  generateDatasetUploadUrl: GenerateDatasetUploadUrlResult;
  /** Generates a new password for a database. */
  generateNewDatabasePassword: GenerateNewDatabasePasswordResult;
  /** Generates a new password for the read-only database user. */
  generateNewDatabaseRoPassword: GenerateNewDatabasePasswordResult;
  /** Generates a webhook URL for a pipeline. */
  generatePipelineWebhookUrl: GeneratePipelineWebhookUrlResult;
  generateWorkspaceToken: GenerateWorkspaceTokenResult;
  inviteOrganizationMember: InviteOrganizationMemberResult;
  inviteWorkspaceMember: InviteWorkspaceMemberResult;
  issueWorkspaceToken: IssueWorkspaceTokenPayload;
  joinWorkspace: JoinWorkspaceResult;
  launchAccessmodAnalysis: LaunchAccessmodAnalysisResult;
  launchNotebookServer: LaunchNotebookServerResult;
  /** Link a dataset with a workspace. */
  linkDataset: LinkDatasetResult;
  /** Logs a message for a pipeline. */
  logPipelineMessage: LogPipelineMessageResult;
  /** Authenticates a user and generates an access token. */
  login: LoginResult;
  /** Logs out the currently authenticated user. */
  logout: LogoutResult;
  /** Pin or unpin a dataset for a workspace. */
  pinDataset: PinDatasetResult;
  prepareAccessmodFileDownload: PrepareAccessmodFileDownloadResult;
  prepareAccessmodFileUpload: PrepareAccessmodFileUploadResult;
  prepareAccessmodFilesetVisualizationDownload: PrepareAccessmodFilesetVisualizationDownloadResult;
  prepareDownloadURL?: Maybe<PrepareDownloadUrlResult>;
  /** Prepare to download an object from a workspace's bucket. */
  prepareObjectDownload: PrepareObjectDownloadResult;
  /** Prepare to upload an object to a workspace's bucket. */
  prepareObjectUpload: PrepareObjectUploadResult;
  /** Prepare to download a file in a dataset version. Files of public datasets can be downloaded by anyone, anonymous included. */
  prepareVersionFileDownload: PrepareVersionFileDownloadResult;
  /** Registers a new user. */
  register: RegisterResult;
  removeFromFavorites: RemoveFromFavoritesResult;
  removeWebappFromShortcuts: RemoveWebappFromShortcutsResult;
  requestAccessmodAccess: RequestAccessmodAccessInputResult;
  resendOrganizationInvitation: ResendOrganizationInvitationResult;
  resendWorkspaceInvitation: ResendWorkspaceInvitationResult;
  /** Sends a password reset email to the user. */
  resetPassword: ResetPasswordResult;
  resolveAssistantProposal: ResolveAssistantProposalResult;
  revokeConnectionProxyTokens: RevokeConnectionProxyTokensResult;
  revokeMCPConnection: RevokeMcpConnectionResult;
  runDAG: RunDagResult;
  /** Runs a pipeline. */
  runPipeline: RunPipelineResult;
  setDAGRunFavorite?: Maybe<SetDagRunFavoriteResult>;
  /** Set a custom metadata attribute to an object instance */
  setMetadataAttribute: SetMetadataAttributeResult;
  /** Sets a new password for the user. */
  setPassword: SetPasswordResult;
  signup: SignupResult;
  /** Stops a pipeline. */
  stopPipeline: StopPipelineResult;
  testConnection: TestConnectionResult;
  updateAccessmodAccessibilityAnalysis: UpdateAccessmodAccessibilityAnalysisResult;
  updateAccessmodFileset: UpdateAccessmodFilesetResult;
  updateAccessmodProject: UpdateAccessmodProjectResult;
  updateAccessmodProjectMember: UpdateAccessmodProjectMemberResult;
  updateAccessmodZonalStatistics: UpdateAccessmodZonalStatisticsResult;
  updateConnection: UpdateConnectionResult;
  updateDAG: UpdateDagResult;
  /** Update a dataset. */
  updateDataset: UpdateDatasetResult;
  /** Update a dataset version. */
  updateDatasetVersion: UpdateDatasetVersionResult;
  updateExternalCollaborator: UpdateExternalCollaboratorResult;
  updateMCPConnection: UpdateMcpConnectionResult;
  updateMembership: UpdateMembershipResult;
  updateOrganization: UpdateOrganizationResult;
  /** Updates the AI settings of the currently authenticated user. */
  updateOrganizationAiSettings: UpdateOrganizationAiSettingsResult;
  updateOrganizationMember: UpdateOrganizationMemberResult;
  updateOrganizationSubscription: UpdateOrganizationSubscriptionResult;
  /** Updates an existing pipeline. */
  updatePipeline: UpdatePipelineResult;
  /**
   * Updates the heartbeat timestamp for the current pipeline run.
   * Must be called by an authenticated pipeline run.
   */
  updatePipelineHeartbeat: UpdatePipelineHeartbeatResult;
  /** Updates the progress of a pipeline. */
  updatePipelineProgress: UpdatePipelineProgressResult;
  /** Updates a pipeline recipient. */
  updatePipelineRecipient: UpdatePipelineRecipientResult;
  /** Updates an existing template. */
  updatePipelineTemplate: UpdateTemplateResult;
  /** Updates a pipeline version. */
  updatePipelineVersion: UpdatePipelineVersionResult;
  /** Updates an existing saved query. */
  updateSavedQuery: UpdateSavedQueryResult;
  updateTeam: UpdateTeamResult;
  /** Updates a template version. */
  updateTemplateVersion: UpdateTemplateVersionResult;
  /** Updates the profile of the currently authenticated user. */
  updateUser: UpdateUserResult;
  updateWebapp: UpdateWebappResult;
  updateWorkspace: UpdateWorkspaceResult;
  updateWorkspaceMember: UpdateWorkspaceMemberResult;
  /** Upgrades a pipeline version using the latest template version. */
  upgradePipelineVersionFromTemplate: UpgradePipelineVersionFromTemplateResult;
  /** Uploads a pipeline. */
  uploadPipeline: UploadPipelineResult;
  /**
   * Saves the py-spy profile of the current pipeline run.
   * Must be called by an authenticated pipeline run that has profiling enabled.
   */
  uploadPipelineRunProfile: UploadPipelineRunProfileResult;
  /** Verifies a device for two-factor authentication. */
  verifyDevice: VerifyDeviceResult;
  /** Completes two-factor authentication for a session opened through SSO. */
  verifyTwoFactorLogin: VerifyTwoFactorLoginResult;
  /** Write text content to a file in a workspace's bucket. Use the overwrite flag to replace an existing file. */
  writeFileContent: WriteFileContentResult;
};


export type MutationAddPipelineOutputArgs = {
  input: AddPipelineOutputInput;
};


export type MutationAddPipelineRecipientArgs = {
  input: CreatePipelineRecipientInput;
};


export type MutationAddToFavoritesArgs = {
  input: AddToFavoritesInput;
};


export type MutationAddWebappToShortcutsArgs = {
  input: AddWebappToShortcutsInput;
};


export type MutationApproveAccessmodAccessRequestArgs = {
  input: ApproveAccessmodAccessRequestInput;
};


export type MutationArchiveWorkspaceArgs = {
  input: ArchiveWorkspaceInput;
};


export type MutationAuthorizeMcpConnectionArgs = {
  input: AuthorizeMcpConnectionInput;
};


export type MutationConvertExternalCollaboratorToMemberArgs = {
  input: ConvertExternalCollaboratorToMemberInput;
};


export type MutationCreateAccessmodAccessibilityAnalysisArgs = {
  input?: InputMaybe<CreateAccessmodAccessibilityAnalysisInput>;
};


export type MutationCreateAccessmodFileArgs = {
  input: CreateAccessmodFileInput;
};


export type MutationCreateAccessmodFilesetArgs = {
  input: CreateAccessmodFilesetInput;
};


export type MutationCreateAccessmodProjectArgs = {
  input: CreateAccessmodProjectInput;
};


export type MutationCreateAccessmodProjectMemberArgs = {
  input: CreateAccessmodProjectMemberInput;
};


export type MutationCreateAccessmodZonalStatisticsArgs = {
  input?: InputMaybe<CreateAccessmodZonalStatisticsInput>;
};


export type MutationCreateAssistantConversationArgs = {
  input: CreateAssistantConversationInput;
};


export type MutationCreateBucketFolderArgs = {
  input: CreateBucketFolderInput;
};


export type MutationCreateConnectionArgs = {
  input: CreateConnectionInput;
};


export type MutationCreateDatasetArgs = {
  input: CreateDatasetInput;
};


export type MutationCreateDatasetVersionArgs = {
  input: CreateDatasetVersionInput;
};


export type MutationCreateDatasetVersionFileArgs = {
  input: CreateDatasetVersionFileInput;
};


export type MutationCreateMembershipArgs = {
  input: CreateMembershipInput;
};


export type MutationCreateOrganizationArgs = {
  input: CreateOrganizationInput;
};


export type MutationCreatePipelineArgs = {
  input: CreatePipelineInput;
};


export type MutationCreatePipelineFromTemplateVersionArgs = {
  input: CreatePipelineFromTemplateVersionInput;
};


export type MutationCreatePipelineTemplateVersionArgs = {
  input: CreatePipelineTemplateVersionInput;
};


export type MutationCreateSavedQueryArgs = {
  input: CreateSavedQueryInput;
};


export type MutationCreateSelfHostedOrganizationArgs = {
  input: CreateSelfHostedOrganizationInput;
};


export type MutationCreateTeamArgs = {
  input: CreateTeamInput;
};


export type MutationCreateWebappArgs = {
  input: CreateWebappInput;
};


export type MutationCreateWorkspaceArgs = {
  input: CreateWorkspaceInput;
};


export type MutationDeclineWorkspaceInvitationArgs = {
  input: DeclineWorkspaceInvitationInput;
};


export type MutationDeleteAccessmodAnalysisArgs = {
  input?: InputMaybe<DeleteAccessmodAnalysisInput>;
};


export type MutationDeleteAccessmodFilesetArgs = {
  input: DeleteAccessmodFilesetInput;
};


export type MutationDeleteAccessmodProjectArgs = {
  input: DeleteAccessmodProjectInput;
};


export type MutationDeleteAccessmodProjectMemberArgs = {
  input: DeleteAccessmodProjectMemberInput;
};


export type MutationDeleteBucketObjectArgs = {
  input: DeleteBucketObjectInput;
};


export type MutationDeleteConnectionArgs = {
  input: DeleteConnectionInput;
};


export type MutationDeleteDatasetArgs = {
  input: DeleteDatasetInput;
};


export type MutationDeleteDatasetLinkArgs = {
  input: DeleteDatasetLinkInput;
};


export type MutationDeleteDatasetVersionArgs = {
  input: DeleteDatasetVersionInput;
};


export type MutationDeleteExternalCollaboratorArgs = {
  input: DeleteExternalCollaboratorInput;
};


export type MutationDeleteMembershipArgs = {
  input: DeleteMembershipInput;
};


export type MutationDeleteMetadataAttributeArgs = {
  input: DeleteMetadataAttributeInput;
};


export type MutationDeleteOrganizationArgs = {
  input: DeleteOrganizationInput;
};


export type MutationDeleteOrganizationInvitationArgs = {
  input: DeleteOrganizationInvitationInput;
};


export type MutationDeleteOrganizationMemberArgs = {
  input: DeleteOrganizationMemberInput;
};


export type MutationDeletePipelineArgs = {
  input?: InputMaybe<DeletePipelineInput>;
};


export type MutationDeletePipelineRecipientArgs = {
  input: DeletePipelineRecipientInput;
};


export type MutationDeletePipelineTemplateArgs = {
  input?: InputMaybe<DeletePipelineTemplateInput>;
};


export type MutationDeletePipelineVersionArgs = {
  input: DeletePipelineVersionInput;
};


export type MutationDeleteSavedQueryArgs = {
  input: DeleteSavedQueryInput;
};


export type MutationDeleteTeamArgs = {
  input: DeleteTeamInput;
};


export type MutationDeleteTemplateVersionArgs = {
  input: DeleteTemplateVersionInput;
};


export type MutationDeleteWebappArgs = {
  input: DeleteWebappInput;
};


export type MutationDeleteWorkspaceArgs = {
  input: DeleteWorkspaceInput;
};


export type MutationDeleteWorkspaceDatabaseTableArgs = {
  input: DeleteWorkspaceDatabaseTableInput;
};


export type MutationDeleteWorkspaceInvitationArgs = {
  input: DeleteWorkspaceInvitationInput;
};


export type MutationDeleteWorkspaceMemberArgs = {
  input: DeleteWorkspaceMemberInput;
};


export type MutationDenyAccessmodAccessRequestArgs = {
  input: DenyAccessmodAccessRequestInput;
};


export type MutationDisableTwoFactorArgs = {
  input?: InputMaybe<DisableTwoFactorInput>;
};


export type MutationDuplicateWorkspaceArgs = {
  input: DuplicateWorkspaceInput;
};


export type MutationEditWebappFileArgs = {
  input: EditWebappFileInput;
};


export type MutationEnableTwoFactorArgs = {
  input?: InputMaybe<EnableTwoFactorInput>;
};


export type MutationGenerateConnectionProxyTokenArgs = {
  input: GenerateConnectionProxyTokenInput;
};


export type MutationGenerateDatasetUploadUrlArgs = {
  input: GenerateDatasetUploadUrlInput;
};


export type MutationGenerateNewDatabasePasswordArgs = {
  input: GenerateNewDatabasePasswordInput;
};


export type MutationGenerateNewDatabaseRoPasswordArgs = {
  input: GenerateNewDatabasePasswordInput;
};


export type MutationGeneratePipelineWebhookUrlArgs = {
  input: GeneratePipelineWebhookUrlInput;
};


export type MutationGenerateWorkspaceTokenArgs = {
  input: GenerateWorkspaceTokenInput;
};


export type MutationInviteOrganizationMemberArgs = {
  input: InviteOrganizationMemberInput;
};


export type MutationInviteWorkspaceMemberArgs = {
  input: InviteWorkspaceMemberInput;
};


export type MutationIssueWorkspaceTokenArgs = {
  input: IssueWorkspaceTokenInput;
};


export type MutationJoinWorkspaceArgs = {
  input: JoinWorkspaceInput;
};


export type MutationLaunchAccessmodAnalysisArgs = {
  input?: InputMaybe<LaunchAccessmodAnalysisInput>;
};


export type MutationLaunchNotebookServerArgs = {
  input: LaunchNotebookServerInput;
};


export type MutationLinkDatasetArgs = {
  input: LinkDatasetInput;
};


export type MutationLogPipelineMessageArgs = {
  input: LogPipelineMessageInput;
};


export type MutationLoginArgs = {
  input: LoginInput;
};


export type MutationPinDatasetArgs = {
  input: PinDatasetInput;
};


export type MutationPrepareAccessmodFileDownloadArgs = {
  input: PrepareAccessmodFileDownloadInput;
};


export type MutationPrepareAccessmodFileUploadArgs = {
  input: PrepareAccessmodFileUploadInput;
};


export type MutationPrepareAccessmodFilesetVisualizationDownloadArgs = {
  input: PrepareAccessmodFilesetVisualizationDownloadInput;
};


export type MutationPrepareDownloadUrlArgs = {
  input: PrepareDownloadUrlInput;
};


export type MutationPrepareObjectDownloadArgs = {
  input: PrepareObjectDownloadInput;
};


export type MutationPrepareObjectUploadArgs = {
  input: PrepareObjectUploadInput;
};


export type MutationPrepareVersionFileDownloadArgs = {
  input: PrepareVersionFileDownloadInput;
};


export type MutationRegisterArgs = {
  input: RegisterInput;
};


export type MutationRemoveFromFavoritesArgs = {
  input: RemoveFromFavoritesInput;
};


export type MutationRemoveWebappFromShortcutsArgs = {
  input: RemoveWebappFromShortcutsInput;
};


export type MutationRequestAccessmodAccessArgs = {
  input: RequestAccessmodAccessInput;
};


export type MutationResendOrganizationInvitationArgs = {
  input: ResendOrganizationInvitationInput;
};


export type MutationResendWorkspaceInvitationArgs = {
  input: ResendWorkspaceInvitationInput;
};


export type MutationResetPasswordArgs = {
  input: ResetPasswordInput;
};


export type MutationResolveAssistantProposalArgs = {
  toolInvocationId: Scalars['UUID']['input'];
};


export type MutationRevokeConnectionProxyTokensArgs = {
  input: RevokeConnectionProxyTokensInput;
};


export type MutationRevokeMcpConnectionArgs = {
  input: RevokeMcpConnectionInput;
};


export type MutationRunDagArgs = {
  input: RunDagInput;
};


export type MutationRunPipelineArgs = {
  input?: InputMaybe<RunPipelineInput>;
};


export type MutationSetDagRunFavoriteArgs = {
  input: SetDagRunFavoriteInput;
};


export type MutationSetMetadataAttributeArgs = {
  input: SetMetadataAttributeInput;
};


export type MutationSetPasswordArgs = {
  input: SetPasswordInput;
};


export type MutationSignupArgs = {
  input: SignupInput;
};


export type MutationStopPipelineArgs = {
  input: StopPipelineInput;
};


export type MutationTestConnectionArgs = {
  input: TestConnectionInput;
};


export type MutationUpdateAccessmodAccessibilityAnalysisArgs = {
  input?: InputMaybe<UpdateAccessmodAccessibilityAnalysisInput>;
};


export type MutationUpdateAccessmodFilesetArgs = {
  input: UpdateAccessmodFilesetInput;
};


export type MutationUpdateAccessmodProjectArgs = {
  input: UpdateAccessmodProjectInput;
};


export type MutationUpdateAccessmodProjectMemberArgs = {
  input: UpdateAccessmodProjectMemberInput;
};


export type MutationUpdateAccessmodZonalStatisticsArgs = {
  input?: InputMaybe<UpdateAccessmodZonalStatisticsInput>;
};


export type MutationUpdateConnectionArgs = {
  input: UpdateConnectionInput;
};


export type MutationUpdateDagArgs = {
  input: UpdateDagInput;
};


export type MutationUpdateDatasetArgs = {
  input: UpdateDatasetInput;
};


export type MutationUpdateDatasetVersionArgs = {
  input: UpdateDatasetVersionInput;
};


export type MutationUpdateExternalCollaboratorArgs = {
  input: UpdateExternalCollaboratorInput;
};


export type MutationUpdateMcpConnectionArgs = {
  input: UpdateMcpConnectionInput;
};


export type MutationUpdateMembershipArgs = {
  input: UpdateMembershipInput;
};


export type MutationUpdateOrganizationArgs = {
  input: UpdateOrganizationInput;
};


export type MutationUpdateOrganizationAiSettingsArgs = {
  input: UpdateOrganizationAiSettingsInput;
};


export type MutationUpdateOrganizationMemberArgs = {
  input: UpdateOrganizationMemberInput;
};


export type MutationUpdateOrganizationSubscriptionArgs = {
  input: UpdateOrganizationSubscriptionInput;
};


export type MutationUpdatePipelineArgs = {
  input: UpdatePipelineInput;
};


export type MutationUpdatePipelineProgressArgs = {
  input: UpdatePipelineProgressInput;
};


export type MutationUpdatePipelineRecipientArgs = {
  input: UpdatePipelineRecipientInput;
};


export type MutationUpdatePipelineTemplateArgs = {
  input: UpdateTemplateInput;
};


export type MutationUpdatePipelineVersionArgs = {
  input: UpdatePipelineVersionInput;
};


export type MutationUpdateSavedQueryArgs = {
  input: UpdateSavedQueryInput;
};


export type MutationUpdateTeamArgs = {
  input: UpdateTeamInput;
};


export type MutationUpdateTemplateVersionArgs = {
  input: UpdateTemplateVersionInput;
};


export type MutationUpdateUserArgs = {
  input: UpdateUserInput;
};


export type MutationUpdateWebappArgs = {
  input: UpdateWebappInput;
};


export type MutationUpdateWorkspaceArgs = {
  input: UpdateWorkspaceInput;
};


export type MutationUpdateWorkspaceMemberArgs = {
  input: UpdateWorkspaceMemberInput;
};


export type MutationUpgradePipelineVersionFromTemplateArgs = {
  input: UpgradePipelineVersionFromTemplateInput;
};


export type MutationUploadPipelineArgs = {
  input: UploadPipelineInput;
};


export type MutationUploadPipelineRunProfileArgs = {
  input: UploadPipelineRunProfileInput;
};


export type MutationVerifyDeviceArgs = {
  input: VerifyDeviceInput;
};


export type MutationVerifyTwoFactorLoginArgs = {
  input: VerifyTwoFactorLoginInput;
};


export type MutationWriteFileContentArgs = {
  input: WriteFileContentInput;
};

export type NotebookServer = {
  __typename?: 'NotebookServer';
  name: Scalars['String']['output'];
  ready: Scalars['Boolean']['output'];
  url: Scalars['String']['output'];
};

export type OidcProvider = {
  __typename?: 'OidcProvider';
  displayName: Scalars['String']['output'];
  id: Scalars['String']['output'];
  /** URL to initiate the login flow for this provider. */
  loginUrl: Scalars['String']['output'];
};

/** The direction in which to order a list of items. */
export enum OrderByDirection {
  Asc = 'ASC',
  Desc = 'DESC'
}

/** The Organization type represents an organization in the system. */
export type Organization = {
  __typename?: 'Organization';
  /** Whether the organization has reached its monthly AI budget. */
  aiBudgetLimitReached: Scalars['Boolean']['output'];
  /** The AI settings of the organization. */
  aiSettings?: Maybe<AiSettings>;
  /** The contact information of the organization. */
  contactInfo: Scalars['String']['output'];
  /** Dataset links available in the organization */
  datasetLinks: DatasetLinkPage;
  /** Datasets available in the organization */
  datasets: DatasetPage;
  /** External collaborators who have workspace access but no organization membership. */
  externalCollaborators: ExternalCollaboratorPage;
  /** The unique identifier of the organization. */
  id: Scalars['UUID']['output'];
  /** The invitations sent to join the organization. */
  invitations: OrganizationInvitationPage;
  /** The logo of the organization (base64 encoded). */
  logo?: Maybe<Scalars['String']['output']>;
  /** The members of the organization. */
  members: OrganizationMembershipPage;
  /** The name of the organization. */
  name: Scalars['String']['output'];
  pendingWorkspaceInvitations: WorkspaceInvitationPage;
  /** The permissions the current user has in the organization. */
  permissions: OrganizationPermissions;
  /** Pipeline tags used within this organization. */
  pipelineTags: Array<Scalars['String']['output']>;
  /** Pipeline template tags used within this organization. */
  pipelineTemplateTags: Array<Scalars['String']['output']>;
  /** The short name of the organization. */
  shortName?: Maybe<Scalars['String']['output']>;
  /** Subscription details with limits. Null for self-hosted deployments. */
  subscription?: Maybe<Subscription>;
  /** The type of the organization. */
  type: Scalars['String']['output'];
  /** The URL of the organization. */
  url: Scalars['String']['output'];
  /** Current resource usage counts. */
  usage: ResourceCounts;
  /** The tags assigned to the workspaces of the organization, used to filter them. */
  workspaceTags: Array<Scalars['String']['output']>;
  /** The workspaces associated with the organization. */
  workspaces: WorkspacePage;
};


/** The Organization type represents an organization in the system. */
export type OrganizationDatasetLinksArgs = {
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
  query?: InputMaybe<Scalars['String']['input']>;
};


/** The Organization type represents an organization in the system. */
export type OrganizationDatasetsArgs = {
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
  query?: InputMaybe<Scalars['String']['input']>;
};


/** The Organization type represents an organization in the system. */
export type OrganizationExternalCollaboratorsArgs = {
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
  term?: InputMaybe<Scalars['String']['input']>;
};


/** The Organization type represents an organization in the system. */
export type OrganizationInvitationsArgs = {
  includeAccepted?: InputMaybe<Scalars['Boolean']['input']>;
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
};


/** The Organization type represents an organization in the system. */
export type OrganizationMembersArgs = {
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
  role?: InputMaybe<OrganizationMembershipRole>;
  term?: InputMaybe<Scalars['String']['input']>;
};


/** The Organization type represents an organization in the system. */
export type OrganizationPendingWorkspaceInvitationsArgs = {
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
};


/** The Organization type represents an organization in the system. */
export type OrganizationWorkspacesArgs = {
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
};

/** The OrganizationInput type represents the input for creating or updating an organization. */
export type OrganizationInput = {
  /** The updated contact information of the organization. */
  contactInfo?: InputMaybe<Scalars['String']['input']>;
  /** The unique identifier of the organization. */
  id: Scalars['UUID']['input'];
  /** The updated name of the organization. */
  name?: InputMaybe<Scalars['String']['input']>;
  /** The updated type of the organization. */
  type?: InputMaybe<Scalars['String']['input']>;
  /** The updated URL of the organization. */
  url?: InputMaybe<Scalars['String']['input']>;
};

/** Represents an invitation to join an organization. */
export type OrganizationInvitation = {
  __typename?: 'OrganizationInvitation';
  createdAt: Scalars['DateTime']['output'];
  email: Scalars['String']['output'];
  id: Scalars['UUID']['output'];
  invitedBy?: Maybe<User>;
  organization: Organization;
  role: OrganizationMembershipRole;
  status: OrganizationInvitationStatus;
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  workspaceInvitations: Array<OrganizationWorkspaceInvitation>;
};

/** Represents a page of organization invitations. */
export type OrganizationInvitationPage = {
  __typename?: 'OrganizationInvitationPage';
  items: Array<OrganizationInvitation>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

/** Represents the status of an organization invitation. */
export enum OrganizationInvitationStatus {
  Accepted = 'ACCEPTED',
  Declined = 'DECLINED',
  Pending = 'PENDING'
}

/**
 * Common interface for organization members and external collaborators.
 * Used by shared UI components that handle both types.
 */
export type OrganizationMember = {
  createdAt: Scalars['DateTime']['output'];
  id: Scalars['UUID']['output'];
  user: User;
  workspaceMemberships: Array<WorkspaceMembership>;
};

/** Represents a membership in an organization. */
export type OrganizationMembership = OrganizationMember & {
  __typename?: 'OrganizationMembership';
  createdAt: Scalars['DateTime']['output'];
  id: Scalars['UUID']['output'];
  organization: Organization;
  role: OrganizationMembershipRole;
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  user: User;
  workspaceMemberships: Array<WorkspaceMembership>;
};

/** Represents a page of organization memberships. */
export type OrganizationMembershipPage = {
  __typename?: 'OrganizationMembershipPage';
  items: Array<OrganizationMembership>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

/** Represents the role of a organization membership. */
export enum OrganizationMembershipRole {
  Admin = 'ADMIN',
  Member = 'MEMBER',
  Owner = 'OWNER'
}

/**
 * The owner of an organization created with createOrganization.
 * An owner without an OpenHEXA account is invited, unless passwordHash is given.
 */
export type OrganizationOwnerInput = {
  email: Scalars['String']['input'];
  /** Used for the account created from passwordHash, or to pre-fill the registration form of an invited owner. */
  firstName?: InputMaybe<Scalars['String']['input']>;
  lastName?: InputMaybe<Scalars['String']['input']>;
  /**
   * The owner's password, already hashed by a Django password hasher, so that the caller never handles it in clear.
   * When given, an owner without an account gets one with this password instead of an invitation, and the caller sends them to loginUrl.
   * Only send it once the owner has proven they own email: whoever holds this password gets the account.
   */
  passwordHash?: InputMaybe<Scalars['String']['input']>;
};

export type OrganizationPermissions = {
  __typename?: 'OrganizationPermissions';
  archiveWorkspace: Scalars['Boolean']['output'];
  createWorkspace: CreateWorkspacePermission;
  delete: Scalars['Boolean']['output'];
  manageMembers: Scalars['Boolean']['output'];
  manageOwners: Scalars['Boolean']['output'];
  update: Scalars['Boolean']['output'];
};

/** Represents a workspace invitation within an organization invitation. */
export type OrganizationWorkspaceInvitation = {
  __typename?: 'OrganizationWorkspaceInvitation';
  role: WorkspaceMembershipRole;
  workspace: Workspace;
};

/** Represents an input parameter of a pipeline. */
export type ParameterInput = {
  choices?: InputMaybe<Array<Scalars['Generic']['input']>>;
  choicesFromFile?: InputMaybe<PipelineParameterChoicesFromFileInput>;
  code: Scalars['String']['input'];
  connection?: InputMaybe<Scalars['String']['input']>;
  default?: InputMaybe<Scalars['Generic']['input']>;
  directory?: InputMaybe<Scalars['String']['input']>;
  disableWhen?: InputMaybe<Scalars['Boolean']['input']>;
  disables?: InputMaybe<Array<Scalars['String']['input']>>;
  help?: InputMaybe<Scalars['String']['input']>;
  multiple?: InputMaybe<Scalars['Boolean']['input']>;
  name?: InputMaybe<Scalars['String']['input']>;
  required?: InputMaybe<Scalars['Boolean']['input']>;
  type: Scalars['String']['input'];
  widget?: InputMaybe<ParameterWidget>;
};

/** Enum representing the type of a parameter. */
export enum ParameterType {
  Bool = 'bool',
  Custom = 'custom',
  Dataset = 'dataset',
  Dhis2 = 'dhis2',
  File = 'file',
  Float = 'float',
  Gcs = 'gcs',
  Iaso = 'iaso',
  Int = 'int',
  Postgresql = 'postgresql',
  S3 = 's3',
  Secret = 'secret',
  Str = 'str'
}

/** Enum representing the type of a parameter widget. */
export enum ParameterWidget {
  Dhis2Datasets = 'DHIS2_DATASETS',
  Dhis2DataElements = 'DHIS2_DATA_ELEMENTS',
  Dhis2DataElementGroups = 'DHIS2_DATA_ELEMENT_GROUPS',
  Dhis2Indicators = 'DHIS2_INDICATORS',
  Dhis2IndicatorGroups = 'DHIS2_INDICATOR_GROUPS',
  Dhis2OrgUnits = 'DHIS2_ORG_UNITS',
  Dhis2OrgUnitGroups = 'DHIS2_ORG_UNIT_GROUPS',
  Dhis2OrgUnitLevels = 'DHIS2_ORG_UNIT_LEVELS',
  IasoForms = 'IASO_FORMS',
  IasoOrgUnits = 'IASO_ORG_UNITS',
  IasoProjects = 'IASO_PROJECTS'
}

/** The PermissionMode enum represents the mode of permissions for a team. */
export enum PermissionMode {
  /** Indicates that the user is an editor of the team. */
  Editor = 'EDITOR',
  /** Indicates that the user is the owner of the team. */
  Owner = 'OWNER',
  /** Indicates that the user is a viewer of the team. */
  Viewer = 'VIEWER'
}

/** Errors that can occur when pinning or unpinning a dataset for a workspace. */
export enum PinDatasetError {
  LinkNotFound = 'LINK_NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED',
  WorkspaceNotFound = 'WORKSPACE_NOT_FOUND'
}

/** Input for pinning or unpinning a dataset for a workspace. */
export type PinDatasetInput = {
  linkId: Scalars['ID']['input'];
  pinned: Scalars['Boolean']['input'];
};

/** Result of pinning or unpinning a dataset for a workspace. */
export type PinDatasetResult = {
  __typename?: 'PinDatasetResult';
  errors: Array<PinDatasetError>;
  link?: Maybe<DatasetLink>;
  success: Scalars['Boolean']['output'];
};

/** Represents a pipeline. */
export type Pipeline = {
  __typename?: 'Pipeline';
  assistantConversations: Array<AssistantConversation>;
  autoUpdateFromTemplate: Scalars['Boolean']['output'];
  code: Scalars['String']['output'];
  config: Scalars['JSON']['output'];
  createdAt: Scalars['DateTime']['output'];
  currentVersion?: Maybe<PipelineVersion>;
  description?: Maybe<Scalars['String']['output']>;
  functionalType?: Maybe<PipelineFunctionalType>;
  hasNewTemplateVersions: Scalars['Boolean']['output'];
  id: Scalars['UUID']['output'];
  name?: Maybe<Scalars['String']['output']>;
  newTemplateVersions: Array<PipelineTemplateVersion>;
  notebookPath?: Maybe<Scalars['String']['output']>;
  permissions: PipelinePermissions;
  recipients: Array<PipelineRecipient>;
  runs: PipelineRunPage;
  schedule?: Maybe<Scalars['String']['output']>;
  scheduledPipelineVersion?: Maybe<PipelineVersion>;
  sourceTemplate?: Maybe<PipelineTemplate>;
  tags: Array<Tag>;
  template?: Maybe<PipelineTemplate>;
  type: PipelineType;
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  versions: PipelineVersionPage;
  webhookEnabled: Scalars['Boolean']['output'];
  webhookUrl?: Maybe<Scalars['String']['output']>;
  workspace: Workspace;
};


/** Represents a pipeline. */
export type PipelineRunsArgs = {
  orderBy?: InputMaybe<PipelineRunOrderBy>;
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
};


/** Represents a pipeline. */
export type PipelineVersionsArgs = {
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
};

/**
 * The task graph of a pipeline version, extracted statically from its code.
 *
 * OpenHEXA does not persist the graph the SDK builds at runtime, so this is derived by parsing
 * the version's `pipeline.py`. It is a lower bound on the real graph: it never invents a
 * dependency, but it cannot see through loops, conditionals, or undecorated helper functions.
 * Notebook versions, and code that cannot be parsed, yield an empty graph.
 */
export type PipelineDag = {
  __typename?: 'PipelineDag';
  edges: Array<PipelineDagEdge>;
  parameters: Array<PipelineParameter>;
  tasks: Array<PipelineDagTask>;
};

/** A dependency in a pipeline version's task graph. */
export type PipelineDagEdge = {
  __typename?: 'PipelineDagEdge';
  source: Scalars['String']['output'];
  target: Scalars['String']['output'];
};

/** A single task in a pipeline version's task graph. */
export type PipelineDagTask = {
  __typename?: 'PipelineDagTask';
  id: Scalars['String']['output'];
  name: Scalars['String']['output'];
};

export enum PipelineError {
  CannotUpdateNotebookPipeline = 'CANNOT_UPDATE_NOTEBOOK_PIPELINE',
  DuplicatePipelineVersionName = 'DUPLICATE_PIPELINE_VERSION_NAME',
  FileNotFound = 'FILE_NOT_FOUND',
  InvalidConfig = 'INVALID_CONFIG',
  InvalidProfile = 'INVALID_PROFILE',
  InvalidTimeoutValue = 'INVALID_TIMEOUT_VALUE',
  InvalidVersionFiles = 'INVALID_VERSION_FILES',
  PermissionDenied = 'PERMISSION_DENIED',
  PipelineAlreadyCompleted = 'PIPELINE_ALREADY_COMPLETED',
  PipelineAlreadyStopped = 'PIPELINE_ALREADY_STOPPED',
  PipelineCodeParsingError = 'PIPELINE_CODE_PARSING_ERROR',
  PipelineDoesNotSupportParameters = 'PIPELINE_DOES_NOT_SUPPORT_PARAMETERS',
  PipelineNotFound = 'PIPELINE_NOT_FOUND',
  PipelineRunsLimitReached = 'PIPELINE_RUNS_LIMIT_REACHED',
  PipelineVersionNotFound = 'PIPELINE_VERSION_NOT_FOUND',
  TableNotFound = 'TABLE_NOT_FOUND',
  WorkspaceNotFound = 'WORKSPACE_NOT_FOUND'
}

/**
 * A single file in a pipeline version.
 *
 * `content` is interpreted according to `encoding`:
 *   * TEXT (default)  — content is a UTF-8 string; suitable for Python code, requirements.txt, READMEs.
 *   * BASE64          — content is base64-encoded raw bytes; use for binary assets bundled with the pipeline.
 */
export type PipelineFileInput = {
  content: Scalars['String']['input'];
  encoding?: InputMaybe<FileEncoding>;
  path: Scalars['String']['input'];
};

/**
 * Represents the functional purpose of a pipeline in data workflows.
 *
 * Categorizes WHAT a pipeline does in terms of business purpose:
 * - extraction: Data ingestion from external sources
 * - transformation: Data processing operations
 * - loading: Data output to destinations
 * - computation: Analytics and computational workflows
 *
 * Used for pipeline categorization, filtering, and workflow organization.
 */
export enum PipelineFunctionalType {
  Computation = 'computation',
  Extraction = 'extraction',
  Loading = 'loading',
  Transformation = 'transformation'
}

/** Represents the notification level for a pipeline recipient. */
export enum PipelineNotificationLevel {
  All = 'ALL',
  Error = 'ERROR'
}

/** Enum representing the possible orderings for pipelines. */
export enum PipelineOrderBy {
  CreatedAtAsc = 'CREATED_AT_ASC',
  CreatedAtDesc = 'CREATED_AT_DESC',
  LastRunDateAsc = 'LAST_RUN_DATE_ASC',
  LastRunDateDesc = 'LAST_RUN_DATE_DESC',
  NameAsc = 'NAME_ASC',
  NameDesc = 'NAME_DESC'
}

/** Represents a parameter of a pipeline. */
export type PipelineParameter = {
  __typename?: 'PipelineParameter';
  choices?: Maybe<Array<Scalars['Generic']['output']>>;
  choicesFromFile?: Maybe<PipelineParameterChoicesFromFile>;
  code: Scalars['String']['output'];
  connection?: Maybe<Scalars['String']['output']>;
  default?: Maybe<Scalars['Generic']['output']>;
  directory?: Maybe<Scalars['String']['output']>;
  disableWhen: Scalars['Boolean']['output'];
  disables: Array<Scalars['String']['output']>;
  help?: Maybe<Scalars['String']['output']>;
  multiple: Scalars['Boolean']['output'];
  name: Scalars['String']['output'];
  required: Scalars['Boolean']['output'];
  type: ParameterType;
  widget?: Maybe<ParameterWidget>;
};

/** File format for a dynamic choices source. */
export enum PipelineParameterChoicesFileFormat {
  Csv = 'csv',
  Json = 'json',
  Yaml = 'yaml',
  Yml = 'yml'
}

/** Describes a dynamic choices source backed by a workspace file. */
export type PipelineParameterChoicesFromFile = {
  __typename?: 'PipelineParameterChoicesFromFile';
  column?: Maybe<Scalars['String']['output']>;
  format?: Maybe<PipelineParameterChoicesFileFormat>;
  path: Scalars['String']['output'];
};

/** Input for a dynamic choices source backed by a workspace file. */
export type PipelineParameterChoicesFromFileInput = {
  column?: InputMaybe<Scalars['String']['input']>;
  format?: InputMaybe<PipelineParameterChoicesFileFormat>;
  path: Scalars['String']['input'];
};

/** Represents the permissions for a pipeline. */
export type PipelinePermissions = {
  __typename?: 'PipelinePermissions';
  createTemplateVersion: CreateTemplateVersionPermission;
  createVersion: Scalars['Boolean']['output'];
  delete: Scalars['Boolean']['output'];
  run: Scalars['Boolean']['output'];
  schedule: Scalars['Boolean']['output'];
  stopPipeline: Scalars['Boolean']['output'];
  update: Scalars['Boolean']['output'];
};

/** Represents a recipient of a pipeline. */
export type PipelineRecipient = {
  __typename?: 'PipelineRecipient';
  id: Scalars['UUID']['output'];
  notificationLevel: PipelineNotificationLevel;
  pipeline: Pipeline;
  user: User;
};

export enum PipelineRecipientError {
  AlreadyExists = 'ALREADY_EXISTS',
  PermissionDenied = 'PERMISSION_DENIED',
  PipelineNotFound = 'PIPELINE_NOT_FOUND',
  RecipientNotFound = 'RECIPIENT_NOT_FOUND',
  UserNotFound = 'USER_NOT_FOUND'
}

export type PipelineResult = SearchResult & {
  __typename?: 'PipelineResult';
  pipeline: Pipeline;
  score: Scalars['Float']['output'];
};

export type PipelineResultPage = {
  __typename?: 'PipelineResultPage';
  items: Array<PipelineResult>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

/** Represents a pipeline run. */
export type PipelineRun = {
  __typename?: 'PipelineRun';
  code: Scalars['String']['output'];
  config: Scalars['JSON']['output'];
  datasetVersions: Array<DatasetVersion>;
  duration?: Maybe<Scalars['Int']['output']>;
  enableDebugLogs: Scalars['Boolean']['output'];
  enableProfiling: Scalars['Boolean']['output'];
  executionDate?: Maybe<Scalars['DateTime']['output']>;
  hasErrorMessages: Scalars['Boolean']['output'];
  id: Scalars['UUID']['output'];
  logs?: Maybe<Scalars['String']['output']>;
  messages: Array<PipelineRunMessage>;
  outputs: Array<PipelineRunOutput>;
  pipeline: Pipeline;
  profile?: Maybe<Scalars['JSON']['output']>;
  progress: Scalars['Int']['output'];
  run_id: Scalars['UUID']['output'];
  sendMailNotifications: Scalars['Boolean']['output'];
  status: PipelineRunStatus;
  stoppedBy?: Maybe<User>;
  timeout?: Maybe<Scalars['Int']['output']>;
  triggerMode?: Maybe<PipelineRunTrigger>;
  user?: Maybe<User>;
  version?: Maybe<PipelineVersion>;
};

/** Represents a message associated with a pipeline run. */
export type PipelineRunMessage = {
  __typename?: 'PipelineRunMessage';
  message: Scalars['String']['output'];
  priority: MessagePriority;
  timestamp?: Maybe<Scalars['DateTime']['output']>;
};

/** Enum representing the possible orderings for pipeline runs. */
export enum PipelineRunOrderBy {
  ExecutionDateAsc = 'EXECUTION_DATE_ASC',
  ExecutionDateDesc = 'EXECUTION_DATE_DESC'
}

/** Represents an output of a pipeline run, which can be either a BucketObject, GenericOutput, or DatabaseTable. */
export type PipelineRunOutput = BucketObject | DatabaseTable | GenericOutput;

/** Represents a page of pipeline runs. */
export type PipelineRunPage = {
  __typename?: 'PipelineRunPage';
  items: Array<PipelineRun>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

/** Enum representing the status of a pipeline run. */
export enum PipelineRunStatus {
  Failed = 'failed',
  Queued = 'queued',
  Running = 'running',
  Skipped = 'skipped',
  Stopped = 'stopped',
  Success = 'success',
  Terminating = 'terminating'
}

export enum PipelineRunTrigger {
  Manual = 'manual',
  Scheduled = 'scheduled',
  Webhook = 'webhook'
}

/** Represents a pipeline template. */
export type PipelineTemplate = {
  __typename?: 'PipelineTemplate';
  code: Scalars['String']['output'];
  config?: Maybe<Scalars['String']['output']>;
  currentVersion?: Maybe<PipelineTemplateVersion>;
  description?: Maybe<Scalars['String']['output']>;
  documentation?: Maybe<Scalars['String']['output']>;
  functionalType?: Maybe<PipelineFunctionalType>;
  id: Scalars['UUID']['output'];
  name: Scalars['String']['output'];
  organization?: Maybe<Organization>;
  permissions: PipelineTemplatePermissions;
  pipelinesCount: Scalars['Int']['output'];
  sourcePipeline?: Maybe<Pipeline>;
  tags: Array<Tag>;
  updatedAt: Scalars['DateTime']['output'];
  validatedAt?: Maybe<Scalars['DateTime']['output']>;
  versions: TemplateVersionPage;
  workspace?: Maybe<Workspace>;
};


/** Represents a pipeline template. */
export type PipelineTemplateVersionsArgs = {
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
};

export enum PipelineTemplateError {
  PermissionDenied = 'PERMISSION_DENIED',
  PipelineTemplateNotFound = 'PIPELINE_TEMPLATE_NOT_FOUND'
}

/** Enum representing the possible orderings for pipeline templates. */
export enum PipelineTemplateOrderBy {
  CreatedAtAsc = 'CREATED_AT_ASC',
  CreatedAtDesc = 'CREATED_AT_DESC',
  NameAsc = 'NAME_ASC',
  NameDesc = 'NAME_DESC',
  PipelinesCountAsc = 'PIPELINES_COUNT_ASC',
  PipelinesCountDesc = 'PIPELINES_COUNT_DESC'
}

/** Represents paged result of fetching pipeline templates. */
export type PipelineTemplatePage = {
  __typename?: 'PipelineTemplatePage';
  items: Array<PipelineTemplate>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

/** Represents the permissions for a pipeline template. */
export type PipelineTemplatePermissions = {
  __typename?: 'PipelineTemplatePermissions';
  delete: Scalars['Boolean']['output'];
  update: Scalars['Boolean']['output'];
};

export type PipelineTemplateResult = SearchResult & {
  __typename?: 'PipelineTemplateResult';
  pipelineTemplate: PipelineTemplate;
  score: Scalars['Float']['output'];
};

export type PipelineTemplateResultPage = {
  __typename?: 'PipelineTemplateResultPage';
  items: Array<PipelineTemplateResult>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

/** Represents a version of a pipeline template. */
export type PipelineTemplateVersion = {
  __typename?: 'PipelineTemplateVersion';
  changelog?: Maybe<Scalars['String']['output']>;
  createdAt: Scalars['DateTime']['output'];
  documentation?: Maybe<Scalars['String']['output']>;
  id: Scalars['UUID']['output'];
  isLatestVersion: Scalars['Boolean']['output'];
  name?: Maybe<Scalars['String']['output']>;
  permissions: PipelineTemplateVersionPermissions;
  sourcePipelineVersion: PipelineVersion;
  template: PipelineTemplate;
  user?: Maybe<User>;
  versionNumber: Scalars['Int']['output'];
};

/** Represents the permissions for a pipeline template version. */
export type PipelineTemplateVersionPermissions = {
  __typename?: 'PipelineTemplateVersionPermissions';
  delete: Scalars['Boolean']['output'];
  update: Scalars['Boolean']['output'];
};

/**
 * Represents the technical implementation format of a pipeline.
 *
 * This determines HOW a pipeline is packaged and executed:
 * - zipFile: Code archive with Python modules (.zip format)
 * - notebook: Jupyter notebook-based pipeline (.ipynb format)
 */
export enum PipelineType {
  Notebook = 'notebook',
  ZipFile = 'zipFile'
}

/** Represents a version of a pipeline. */
export type PipelineVersion = {
  __typename?: 'PipelineVersion';
  config?: Maybe<Scalars['JSON']['output']>;
  createdAt: Scalars['DateTime']['output'];
  dag: PipelineDag;
  description?: Maybe<Scalars['String']['output']>;
  externalLink?: Maybe<Scalars['URL']['output']>;
  files: Array<FileNode>;
  id: Scalars['UUID']['output'];
  isLatestVersion: Scalars['Boolean']['output'];
  missingScheduleParameters: Array<Scalars['String']['output']>;
  name?: Maybe<Scalars['String']['output']>;
  /** @deprecated Use 'versionNumber' instead */
  number?: Maybe<Scalars['Int']['output']>;
  parameters: Array<PipelineParameter>;
  permissions: PipelineVersionPermissions;
  pipeline: Pipeline;
  templateVersion?: Maybe<PipelineTemplateVersion>;
  timeout?: Maybe<Scalars['Int']['output']>;
  user?: Maybe<User>;
  versionName: Scalars['String']['output'];
  versionNumber: Scalars['Int']['output'];
  zipfile: Scalars['String']['output'];
};

/** Represents a page of pipeline versions. */
export type PipelineVersionPage = {
  __typename?: 'PipelineVersionPage';
  items: Array<PipelineVersion>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

/** Represents the permissions for a pipeline version. */
export type PipelineVersionPermissions = {
  __typename?: 'PipelineVersionPermissions';
  delete: Scalars['Boolean']['output'];
  update: Scalars['Boolean']['output'];
};

/** Represents a page of pipelines. */
export type PipelinesPage = {
  __typename?: 'PipelinesPage';
  items: Array<Pipeline>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

/** PostgreSQL connection object */
export type PostgreSqlConnection = Connection & {
  __typename?: 'PostgreSQLConnection';
  createdAt: Scalars['DateTime']['output'];
  description?: Maybe<Scalars['String']['output']>;
  fields: Array<ConnectionField>;
  id: Scalars['String']['output'];
  name: Scalars['String']['output'];
  permissions: ConnectionPermissions;
  slug: Scalars['String']['output'];
  type: ConnectionType;
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  user?: Maybe<User>;
};

export type PrepareAccessmodFileDownloadInput = {
  fileId: Scalars['String']['input'];
};

export type PrepareAccessmodFileDownloadResult = {
  __typename?: 'PrepareAccessmodFileDownloadResult';
  downloadUrl?: Maybe<Scalars['String']['output']>;
  success: Scalars['Boolean']['output'];
};

export type PrepareAccessmodFileUploadInput = {
  filesetId: Scalars['String']['input'];
  mimeType: Scalars['String']['input'];
};

export type PrepareAccessmodFileUploadResult = {
  __typename?: 'PrepareAccessmodFileUploadResult';
  fileUri?: Maybe<Scalars['String']['output']>;
  success: Scalars['Boolean']['output'];
  uploadUrl?: Maybe<Scalars['String']['output']>;
};

export type PrepareAccessmodFilesetVisualizationDownloadInput = {
  id: Scalars['String']['input'];
};

export type PrepareAccessmodFilesetVisualizationDownloadResult = {
  __typename?: 'PrepareAccessmodFilesetVisualizationDownloadResult';
  success: Scalars['Boolean']['output'];
  url?: Maybe<Scalars['String']['output']>;
};

export type PrepareDownloadUrlInput = {
  uri: Scalars['URL']['input'];
};

export type PrepareDownloadUrlResult = {
  __typename?: 'PrepareDownloadURLResult';
  success: Scalars['Boolean']['output'];
  url?: Maybe<Scalars['URL']['output']>;
};

/** Errors that can occur when preparing to download an object from a workspace's bucket. */
export enum PrepareObjectDownloadError {
  InvalidPath = 'INVALID_PATH',
  NotFound = 'NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

export type PrepareObjectDownloadInput = {
  forceAttachment?: InputMaybe<Scalars['Boolean']['input']>;
  objectKey: Scalars['String']['input'];
  workspaceSlug: Scalars['String']['input'];
};

/** The result of preparing to download an object from a workspace's bucket. */
export type PrepareObjectDownloadResult = {
  __typename?: 'PrepareObjectDownloadResult';
  downloadUrl?: Maybe<Scalars['URL']['output']>;
  errors: Array<PrepareObjectDownloadError>;
  success: Scalars['Boolean']['output'];
};

/** Errors that can occur when preparing to upload an object to a workspace's bucket. */
export enum PrepareObjectUploadError {
  InvalidPath = 'INVALID_PATH',
  PermissionDenied = 'PERMISSION_DENIED'
}

/**
 * Input for preparing to upload an object to a workspace's bucket.
 * The `contentType`
 */
export type PrepareObjectUploadInput = {
  contentType?: InputMaybe<Scalars['String']['input']>;
  objectKey: Scalars['String']['input'];
  workspaceSlug: Scalars['String']['input'];
};

/** The result of preparing to upload an object to a workspace's bucket. It contains a URL that can be used to upload the object using a PUT request. */
export type PrepareObjectUploadResult = {
  __typename?: 'PrepareObjectUploadResult';
  errors: Array<PrepareObjectUploadError>;
  headers?: Maybe<Scalars['JSON']['output']>;
  success: Scalars['Boolean']['output'];
  /** Url to upload the object to. The contentType passed with the PUT request should match the one passed in the input. */
  uploadUrl?: Maybe<Scalars['URL']['output']>;
};

/** Errors that can occur when preparing a dataset version file download. */
export enum PrepareVersionFileDownloadError {
  FileNotFound = 'FILE_NOT_FOUND',
  FileNotUploaded = 'FILE_NOT_UPLOADED',
  PermissionDenied = 'PERMISSION_DENIED'
}

/** Input for preparing a dataset version file download. */
export type PrepareVersionFileDownloadInput = {
  fileId: Scalars['ID']['input'];
};

/** Result of preparing a dataset version file download. */
export type PrepareVersionFileDownloadResult = {
  __typename?: 'PrepareVersionFileDownloadResult';
  downloadUrl?: Maybe<Scalars['String']['output']>;
  errors: Array<PrepareVersionFileDownloadError>;
  success: Scalars['Boolean']['output'];
};

/**
 * What anyone with its permalink may read of a public saved query: neither its SQL,
 * nor who wrote it, nor the workspace it belongs to.
 */
export type PublicSavedQuery = {
  __typename?: 'PublicSavedQuery';
  description?: Maybe<Scalars['String']['output']>;
  name: Scalars['String']['output'];
  slug: Scalars['String']['output'];
};

export type Query = {
  __typename?: 'Query';
  accessmodAccessRequests: AccessmodAccessRequestPage;
  accessmodAnalyses: AccessmodAnalysisPage;
  accessmodAnalysis?: Maybe<AccessmodAnalysis>;
  accessmodFileset?: Maybe<AccessmodFileset>;
  accessmodFilesetRole?: Maybe<AccessmodFilesetRole>;
  accessmodFilesetRoles: Array<AccessmodFilesetRole>;
  accessmodFilesets: AccessmodFilesetPage;
  accessmodProject?: Maybe<AccessmodProject>;
  accessmodProjects: AccessmodProjectPage;
  /** The current user's duplication that is still queued or running, if any. */
  activeWorkspaceCopyRun?: Maybe<WorkspaceCopyRun>;
  aiLabels: AiLabels;
  assistantConversation?: Maybe<AssistantConversation>;
  boundaries: Array<WhoBoundary>;
  /** Retrieves the configuration of the system. */
  config: Config;
  connection?: Maybe<Connection>;
  connectionBySlug?: Maybe<Connection>;
  countries: Array<Country>;
  country?: Maybe<Country>;
  dag?: Maybe<Dag>;
  dagRun?: Maybe<DagRun>;
  dags: DagPage;
  databaseTable?: Maybe<DatabaseTable>;
  /** Get a dataset by its ID. Public datasets are returned to anyone, anonymous included. */
  dataset?: Maybe<Dataset>;
  /** Get a dataset link by its id. */
  datasetLink?: Maybe<DatasetLink>;
  /** Get a dataset link by its slug. */
  datasetLinkBySlug?: Maybe<DatasetLink>;
  /** Get a dataset by its slug. */
  datasetVersion?: Maybe<DatasetVersion>;
  /** Get a dataset file by its id. Files of public datasets are returned to anyone, anonymous included. */
  datasetVersionFile?: Maybe<DatasetVersionFile>;
  /** Search datasets. */
  datasets: DatasetPage;
  /** Runs a saved query against the workspace database and returns its result, without exposing the SQL. Open to anonymous callers for public queries. */
  executeSavedQuery: ExecuteSqlResult;
  /** Get a file by its path within a workspace. */
  getFileByPath?: Maybe<BucketObject>;
  /**
   * Find files in a workspace's bucket by path pattern, e.g. `**\/*.csv`: `*` stays within a
   * directory and `**` spans any depth. prefix narrows the listing to one directory.
   * Hidden files are skipped.
   */
  globFiles: GlobFilesResult;
  /** The consent context for a pending authorization, by OAuth client id. */
  mcpAuthorizationRequest?: Maybe<McpAuthorizationRequest>;
  /** The MCP clients the current user has connected. */
  mcpConnections: Array<McpConnection>;
  /**
   * Every tool the MCP server exposes, with the access each one needs. Lets the
   * permission editor show which tools a resource family actually covers.
   */
  mcpTools: Array<McpTool>;
  /** Retrieves the currently authenticated user. */
  me: Me;
  metadataAttributes: Array<Maybe<MetadataAttribute>>;
  notebooksUrl: Scalars['URL']['output'];
  organization?: Maybe<Organization>;
  /**
   * Retrieves a list of organizations.
   * If directMembershipOnly is true, only returns organizations where the user is a direct member (not via workspace access).
   */
  organizations: Array<Organization>;
  pendingWorkspaceInvitations: WorkspaceInvitationPage;
  /** Retrieves a pipeline by ID. */
  pipeline?: Maybe<Pipeline>;
  /** Retrieves a pipeline by workspace slug and code. */
  pipelineByCode?: Maybe<Pipeline>;
  /**
   * Resolves the list of choices for a parameter backed by a workspace file.
   * Returns a list of string values read from the file at the time of the call.
   */
  pipelineParameterChoices?: Maybe<Array<Scalars['String']['output']>>;
  /** Retrieves a pipeline run by ID. */
  pipelineRun?: Maybe<PipelineRun>;
  /** Retrieves a pipeline template version by ID. */
  pipelineTemplateVersion?: Maybe<PipelineTemplateVersion>;
  /** Retrieves a page of pipeline templates. */
  pipelineTemplates: PipelineTemplatePage;
  /** Retrieves a pipeline version by ID. */
  pipelineVersion?: Maybe<PipelineVersion>;
  /** Retrieves a page of pipelines ordered by relevant name. */
  pipelines: PipelinesPage;
  /** Get a public dataset by its public slug, for anyone, anonymous included. */
  publicDataset?: Maybe<Dataset>;
  /** Retrieves a public saved query by its slug, for anyone, anonymous included. */
  publicSavedQuery?: Maybe<PublicSavedQuery>;
  /**
   * Read the text content of a file from a workspace's bucket. startLine and endLine
   * (1-indexed, inclusive) select a window. lineNumbers prefixes each line with its number
   * and returns at most 2000 lines, clipping lines over 2000 characters. A full read is
   * limited to 1 MB files; a windowed read (a line range or lineNumbers) to 10 MB files,
   * and without lineNumbers to a 1 MB window.
   */
  readFileContent: ReadFileContentResult;
  readWebappFile: ReadWebappFileResult;
  /** Retrieves a saved query by its id. When a workspace slug is given, the lookup is scoped to that workspace. */
  savedQuery?: Maybe<SavedQuery>;
  /** Retrieves a saved query by its slug, which is unique across workspaces. */
  savedQueryBySlug?: Maybe<SavedQuery>;
  searchDatabaseTables: DatabaseTableResultPage;
  searchDatasets: DatasetResultPage;
  searchFiles: FileResultPage;
  searchPipelineTemplates: PipelineTemplateResultPage;
  searchPipelines: PipelineResultPage;
  supersetInstances: Array<SupersetInstance>;
  team?: Maybe<Team>;
  teams: TeamPage;
  /** Retrieves a template by workspace slug and code. */
  templateByCode?: Maybe<PipelineTemplate>;
  /** Search users. */
  users: Array<User>;
  webapp?: Maybe<Webapp>;
  webapps: WebappsPage;
  workspace?: Maybe<Workspace>;
  workspaceCopyRun?: Maybe<WorkspaceCopyRun>;
  workspaces: WorkspacePage;
};


export type QueryAccessmodAccessRequestsArgs = {
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
};


export type QueryAccessmodAnalysesArgs = {
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
  projectId: Scalars['String']['input'];
};


export type QueryAccessmodAnalysisArgs = {
  id?: InputMaybe<Scalars['String']['input']>;
};


export type QueryAccessmodFilesetArgs = {
  id?: InputMaybe<Scalars['String']['input']>;
};


export type QueryAccessmodFilesetRoleArgs = {
  id: Scalars['String']['input'];
};


export type QueryAccessmodFilesetsArgs = {
  mode?: InputMaybe<AccessmodFilesetMode>;
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
  projectId: Scalars['String']['input'];
  roleId?: InputMaybe<Scalars['String']['input']>;
  term?: InputMaybe<Scalars['String']['input']>;
};


export type QueryAccessmodProjectArgs = {
  id?: InputMaybe<Scalars['String']['input']>;
};


export type QueryAccessmodProjectsArgs = {
  countries?: InputMaybe<Array<Scalars['String']['input']>>;
  orderBy?: InputMaybe<AccessmodProjectOrder>;
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
  teams?: InputMaybe<Array<Scalars['String']['input']>>;
  term?: InputMaybe<Scalars['String']['input']>;
};


export type QueryAssistantConversationArgs = {
  id: Scalars['UUID']['input'];
};


export type QueryBoundariesArgs = {
  country_code: Scalars['String']['input'];
  level: Scalars['String']['input'];
};


export type QueryConnectionArgs = {
  id: Scalars['UUID']['input'];
};


export type QueryConnectionBySlugArgs = {
  connectionSlug: Scalars['String']['input'];
  workspaceSlug: Scalars['String']['input'];
};


export type QueryCountryArgs = {
  alpha3?: InputMaybe<Scalars['String']['input']>;
  code?: InputMaybe<Scalars['String']['input']>;
};


export type QueryDagArgs = {
  id: Scalars['UUID']['input'];
};


export type QueryDagRunArgs = {
  id: Scalars['UUID']['input'];
};


export type QueryDagsArgs = {
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
};


export type QueryDatabaseTableArgs = {
  id: Scalars['String']['input'];
};


export type QueryDatasetArgs = {
  id: Scalars['ID']['input'];
};


export type QueryDatasetLinkArgs = {
  id: Scalars['ID']['input'];
};


export type QueryDatasetLinkBySlugArgs = {
  datasetSlug: Scalars['String']['input'];
  workspaceSlug: Scalars['String']['input'];
};


export type QueryDatasetVersionArgs = {
  id: Scalars['ID']['input'];
};


export type QueryDatasetVersionFileArgs = {
  id: Scalars['ID']['input'];
};


export type QueryDatasetsArgs = {
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
  query?: InputMaybe<Scalars['String']['input']>;
};


export type QueryExecuteSavedQueryArgs = {
  input: ExecuteSavedQueryInput;
};


export type QueryGetFileByPathArgs = {
  path: Scalars['String']['input'];
  workspaceSlug: Scalars['String']['input'];
};


export type QueryGlobFilesArgs = {
  pattern: Scalars['String']['input'];
  prefix?: InputMaybe<Scalars['String']['input']>;
  workspaceSlug: Scalars['String']['input'];
};


export type QueryMcpAuthorizationRequestArgs = {
  clientId: Scalars['String']['input'];
};


export type QueryMetadataAttributesArgs = {
  targetId: Scalars['OpaqueID']['input'];
};


export type QueryOrganizationArgs = {
  id: Scalars['UUID']['input'];
};


export type QueryOrganizationsArgs = {
  directMembershipOnly?: InputMaybe<Scalars['Boolean']['input']>;
};


export type QueryPendingWorkspaceInvitationsArgs = {
  page?: Scalars['Int']['input'];
  perPage?: InputMaybe<Scalars['Int']['input']>;
};


export type QueryPipelineArgs = {
  id: Scalars['UUID']['input'];
};


export type QueryPipelineByCodeArgs = {
  code: Scalars['String']['input'];
  workspaceSlug: Scalars['String']['input'];
};


export type QueryPipelineParameterChoicesArgs = {
  parameterCode: Scalars['String']['input'];
  pipelineVersionId: Scalars['UUID']['input'];
};


export type QueryPipelineRunArgs = {
  id: Scalars['UUID']['input'];
};


export type QueryPipelineTemplateVersionArgs = {
  id: Scalars['UUID']['input'];
};


export type QueryPipelineTemplatesArgs = {
  functionalType?: InputMaybe<PipelineFunctionalType>;
  isValidated?: InputMaybe<Scalars['Boolean']['input']>;
  orderBy?: InputMaybe<PipelineTemplateOrderBy>;
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
  search?: InputMaybe<Scalars['String']['input']>;
  tags?: InputMaybe<Array<Scalars['String']['input']>>;
  workspaceSlug?: InputMaybe<Scalars['String']['input']>;
};


export type QueryPipelineVersionArgs = {
  id: Scalars['UUID']['input'];
};


export type QueryPipelinesArgs = {
  functionalType?: InputMaybe<PipelineFunctionalType>;
  lastRunStates?: InputMaybe<Array<PipelineRunStatus>>;
  name?: InputMaybe<Scalars['String']['input']>;
  orderBy?: InputMaybe<PipelineOrderBy>;
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
  search?: InputMaybe<Scalars['String']['input']>;
  tags?: InputMaybe<Array<Scalars['String']['input']>>;
  workspaceSlug?: InputMaybe<Scalars['String']['input']>;
};


export type QueryPublicDatasetArgs = {
  slug: Scalars['String']['input'];
};


export type QueryPublicSavedQueryArgs = {
  slug: Scalars['String']['input'];
};


export type QueryReadFileContentArgs = {
  endLine?: InputMaybe<Scalars['Int']['input']>;
  filePath: Scalars['String']['input'];
  lineNumbers?: InputMaybe<Scalars['Boolean']['input']>;
  startLine?: InputMaybe<Scalars['Int']['input']>;
  workspaceSlug: Scalars['String']['input'];
};


export type QueryReadWebappFileArgs = {
  endLine?: InputMaybe<Scalars['Int']['input']>;
  path: Scalars['String']['input'];
  startLine?: InputMaybe<Scalars['Int']['input']>;
  webappSlug: Scalars['String']['input'];
  workspaceSlug: Scalars['String']['input'];
};


export type QuerySavedQueryArgs = {
  id: Scalars['ID']['input'];
  workspaceSlug?: InputMaybe<Scalars['String']['input']>;
};


export type QuerySavedQueryBySlugArgs = {
  slug: Scalars['String']['input'];
};


export type QuerySearchDatabaseTablesArgs = {
  organizationId?: InputMaybe<Scalars['UUID']['input']>;
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
  query: Scalars['String']['input'];
  workspaceSlugs?: InputMaybe<Array<InputMaybe<Scalars['String']['input']>>>;
};


export type QuerySearchDatasetsArgs = {
  organizationId?: InputMaybe<Scalars['UUID']['input']>;
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
  query: Scalars['String']['input'];
  workspaceSlugs?: InputMaybe<Array<InputMaybe<Scalars['String']['input']>>>;
};


export type QuerySearchFilesArgs = {
  organizationId?: InputMaybe<Scalars['UUID']['input']>;
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
  prefix?: InputMaybe<Scalars['String']['input']>;
  query: Scalars['String']['input'];
  workspaceSlugs?: InputMaybe<Array<InputMaybe<Scalars['String']['input']>>>;
};


export type QuerySearchPipelineTemplatesArgs = {
  organizationId?: InputMaybe<Scalars['UUID']['input']>;
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
  query: Scalars['String']['input'];
  workspaceSlugs?: InputMaybe<Array<InputMaybe<Scalars['String']['input']>>>;
};


export type QuerySearchPipelinesArgs = {
  functionalType?: InputMaybe<PipelineFunctionalType>;
  organizationId?: InputMaybe<Scalars['UUID']['input']>;
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
  query: Scalars['String']['input'];
  workspaceSlugs?: InputMaybe<Array<InputMaybe<Scalars['String']['input']>>>;
};


export type QuerySupersetInstancesArgs = {
  workspaceSlug: Scalars['String']['input'];
};


export type QueryTeamArgs = {
  id: Scalars['UUID']['input'];
};


export type QueryTeamsArgs = {
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
  term?: InputMaybe<Scalars['String']['input']>;
};


export type QueryTemplateByCodeArgs = {
  code: Scalars['String']['input'];
};


export type QueryUsersArgs = {
  organizationId?: InputMaybe<Scalars['UUID']['input']>;
  query: Scalars['String']['input'];
  workspaceSlug?: InputMaybe<Scalars['String']['input']>;
};


export type QueryWebappArgs = {
  slug: Scalars['String']['input'];
  workspaceSlug: Scalars['String']['input'];
};


export type QueryWebappsArgs = {
  favorite?: InputMaybe<Scalars['Boolean']['input']>;
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
  workspaceSlug?: InputMaybe<Scalars['String']['input']>;
};


export type QueryWorkspaceArgs = {
  slug: Scalars['String']['input'];
};


export type QueryWorkspaceCopyRunArgs = {
  id: Scalars['UUID']['input'];
};


export type QueryWorkspacesArgs = {
  organizationId?: InputMaybe<Scalars['UUID']['input']>;
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
  query?: InputMaybe<Scalars['String']['input']>;
  tags?: InputMaybe<Array<Scalars['String']['input']>>;
};

/** One sort key of a query result. */
export type QueryResultOrderBy = {
  /** A column of the result, by name. */
  column: Scalars['String']['input'];
  direction?: InputMaybe<OrderByDirection>;
};

/** Describes the page a query result holds. */
export type QueryResultPageInfo = {
  __typename?: 'QueryResultPageInfo';
  /** Pass as `after`, with the same `orderBy`, to get the next page. Null on the last page. */
  endCursor?: Maybe<Scalars['String']['output']>;
  hasNextPage: Scalars['Boolean']['output'];
  hasPreviousPage: Scalars['Boolean']['output'];
  pageNumber?: Maybe<Scalars['Int']['output']>;
  /** Pass as `before`, with the same `orderBy`, to get the previous page. Null on the first page. */
  startCursor?: Maybe<Scalars['String']['output']>;
  totalItems?: Maybe<Scalars['Int']['output']>;
  totalPages?: Maybe<Scalars['Int']['output']>;
};

export enum ReadFileContentError {
  FileTooLarge = 'FILE_TOO_LARGE',
  InvalidPath = 'INVALID_PATH',
  NotAFile = 'NOT_A_FILE',
  NotFound = 'NOT_FOUND',
  NotUtf8 = 'NOT_UTF8',
  PermissionDenied = 'PERMISSION_DENIED'
}

export type ReadFileContentResult = {
  __typename?: 'ReadFileContentResult';
  content?: Maybe<Scalars['String']['output']>;
  /** Last line of the returned window (inclusive). */
  endLine?: Maybe<Scalars['Int']['output']>;
  errors: Array<ReadFileContentError>;
  /** Set when the window is partial or empty, telling how to read on. */
  notice?: Maybe<Scalars['String']['output']>;
  size?: Maybe<Scalars['Int']['output']>;
  /** First line of the returned window (1-indexed). */
  startLine?: Maybe<Scalars['Int']['output']>;
  success: Scalars['Boolean']['output'];
  /** Number of lines in the whole file. */
  totalLines?: Maybe<Scalars['Int']['output']>;
};

/** Represents the error message for reading a web app file. */
export enum ReadWebappFileError {
  BinaryFile = 'BINARY_FILE',
  FileTooLarge = 'FILE_TOO_LARGE',
  PathNotFound = 'PATH_NOT_FOUND',
  WebappsNotConfigured = 'WEBAPPS_NOT_CONFIGURED',
  WebappNotFound = 'WEBAPP_NOT_FOUND'
}

/**
 * Represents the result of reading a single text file from a static web app.
 * When startLine/endLine are provided, content is limited to that line window
 * and the window bounds and total line count are returned.
 */
export type ReadWebappFileResult = {
  __typename?: 'ReadWebappFileResult';
  content?: Maybe<Scalars['String']['output']>;
  endLine?: Maybe<Scalars['Int']['output']>;
  errors: Array<ReadWebappFileError>;
  path?: Maybe<Scalars['String']['output']>;
  startLine?: Maybe<Scalars['Int']['output']>;
  success: Scalars['Boolean']['output'];
  totalLines?: Maybe<Scalars['Int']['output']>;
};

/** The RegisterError enum represents the possible errors that can occur during the register mutation. */
export enum RegisterError {
  /** Indicates that the user is already logged in. */
  AlreadyLoggedIn = 'ALREADY_LOGGED_IN',
  /** Indicates that the email address is already taken. */
  EmailTaken = 'EMAIL_TAKEN',
  /** Indicates that the provided password is invalid. */
  InvalidPassword = 'INVALID_PASSWORD',
  /** Indicates that the invitation token is invalid. */
  InvalidToken = 'INVALID_TOKEN',
  /** Indicates that the provided passwords do not match. */
  PasswordMismatch = 'PASSWORD_MISMATCH'
}

/** The RegisterInput type represents the input for the register mutation. */
export type RegisterInput = {
  /** The first name of the user. */
  firstName: Scalars['String']['input'];
  /** The invitation token for registration. */
  invitationToken: Scalars['String']['input'];
  /** The last name of the user. */
  lastName: Scalars['String']['input'];
  /** The first password for registration. */
  password1: Scalars['String']['input'];
  /** The second password for registration (confirmation). */
  password2: Scalars['String']['input'];
};

/** The RegisterResult type represents the result of the register mutation. */
export type RegisterResult = {
  __typename?: 'RegisterResult';
  /** The list of errors that occurred during the registration process. */
  errors?: Maybe<Array<RegisterError>>;
  /** Indicates whether the registration was successful. */
  success: Scalars['Boolean']['output'];
};

/** Represents the error message for removing a web app from favorites. */
export enum RemoveFromFavoritesError {
  WebappNotFound = 'WEBAPP_NOT_FOUND'
}

/** Represents the input for removing a web app from favorites. */
export type RemoveFromFavoritesInput = {
  webappId: Scalars['ID']['input'];
};

/** Represents the result of removing a web app from favorites. */
export type RemoveFromFavoritesResult = {
  __typename?: 'RemoveFromFavoritesResult';
  errors: Array<RemoveFromFavoritesError>;
  success: Scalars['Boolean']['output'];
};

/** Represents the error message for removing a webapp from shortcuts. */
export enum RemoveWebappFromShortcutsError {
  ItemNotFound = 'ITEM_NOT_FOUND'
}

/** Represents the input for removing a webapp from shortcuts. */
export type RemoveWebappFromShortcutsInput = {
  webappId: Scalars['UUID']['input'];
};

/** Represents the result of removing a webapp from shortcuts. */
export type RemoveWebappFromShortcutsResult = {
  __typename?: 'RemoveWebappFromShortcutsResult';
  errors: Array<RemoveWebappFromShortcutsError>;
  success: Scalars['Boolean']['output'];
};

export enum RequestAccessmodAccessError {
  AlreadyExists = 'ALREADY_EXISTS',
  Invalid = 'INVALID',
  MustAcceptTos = 'MUST_ACCEPT_TOS'
}

export type RequestAccessmodAccessInput = {
  acceptTos: Scalars['Boolean']['input'];
  email: Scalars['String']['input'];
  firstName: Scalars['String']['input'];
  lastName: Scalars['String']['input'];
};

export type RequestAccessmodAccessInputResult = {
  __typename?: 'RequestAccessmodAccessInputResult';
  errors: Array<RequestAccessmodAccessError>;
  success: Scalars['Boolean']['output'];
};

/** The ResendOrganizationInvitationError enum represents the possible errors that can occur during the resendOrganizationInvitation mutation. */
export enum ResendOrganizationInvitationError {
  InvitationNotFound = 'INVITATION_NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

/** The ResendOrganizationInvitationInput type represents the input for the resendOrganizationInvitation mutation. */
export type ResendOrganizationInvitationInput = {
  /** The unique identifier of the organization invitation to resend. */
  id: Scalars['UUID']['input'];
};

/** The ResendOrganizationInvitationResult type represents the result of the resendOrganizationInvitation mutation. */
export type ResendOrganizationInvitationResult = {
  __typename?: 'ResendOrganizationInvitationResult';
  errors: Array<ResendOrganizationInvitationError>;
  success: Scalars['Boolean']['output'];
};

/** Represents the error types for resending a workspace invitation. */
export enum ResendWorkspaceInvitationError {
  InvitationNotFound = 'INVITATION_NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

/** Represents the input for resending a workspace invitation. */
export type ResendWorkspaceInvitationInput = {
  invitationId: Scalars['UUID']['input'];
};

/** Represents the result of resending a workspace invitation. */
export type ResendWorkspaceInvitationResult = {
  __typename?: 'ResendWorkspaceInvitationResult';
  errors: Array<ResendWorkspaceInvitationError>;
  success: Scalars['Boolean']['output'];
};

/** The ResetPasswordInput type represents the input for the resetPassword mutation. */
export type ResetPasswordInput = {
  /** The email address of the user. */
  email: Scalars['String']['input'];
};

/** The ResetPasswordResult type represents the result of the resetPassword mutation. */
export type ResetPasswordResult = {
  __typename?: 'ResetPasswordResult';
  /** Indicates whether the password reset was successful. */
  success: Scalars['Boolean']['output'];
};

export enum ResolveAssistantProposalError {
  NotFound = 'NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

export type ResolveAssistantProposalResult = {
  __typename?: 'ResolveAssistantProposalResult';
  errors: Array<ResolveAssistantProposalError>;
  success: Scalars['Boolean']['output'];
  toolInvocation?: Maybe<AssistantToolSegment>;
};

/** Resource counts */
export type ResourceCounts = {
  __typename?: 'ResourceCounts';
  /** AI budget / usage in USD. As usage: AI spend for the current month. As a limit: the monthly AI budget. */
  aiBudget: Scalars['Float']['output'];
  /** Number of pipeline runs. */
  pipelineRuns: Scalars['Int']['output'];
  /** Number of users. */
  users: Scalars['Int']['output'];
  /** Number of workspaces. */
  workspaces: Scalars['Int']['output'];
};

/** Input type for resource counts (used for subscription limits). */
export type ResourceCountsInput = {
  /** Maximum pipeline timeout in seconds. */
  maxPipelineTimeout?: InputMaybe<Scalars['Int']['input']>;
  /** Monthly AI budget in USD. Defaults to 0 (AI disabled) if not provided. */
  monthlyAiBudget?: InputMaybe<Scalars['Int']['input']>;
  /** JupyterHub profile to use (e.g., "trial"). */
  notebookProfile?: InputMaybe<Scalars['String']['input']>;
  /** CPU limit for pipeline pods (e.g., "1"). */
  pipelineCpuLimit?: InputMaybe<Scalars['String']['input']>;
  /** Memory limit for pipeline pods (e.g., "1G"). */
  pipelineMemoryLimit?: InputMaybe<Scalars['String']['input']>;
  /** Number of pipeline runs. */
  pipelineRuns: Scalars['Int']['input'];
  /** Number of users. */
  users: Scalars['Int']['input'];
  /** Number of workspaces. */
  workspaces: Scalars['Int']['input'];
};

export enum RevokeConnectionProxyTokensError {
  ConnectionNotFound = 'CONNECTION_NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

export type RevokeConnectionProxyTokensInput = {
  connectionSlug: Scalars['String']['input'];
  userId?: InputMaybe<Scalars['UUID']['input']>;
  workspaceSlug: Scalars['String']['input'];
};

export type RevokeConnectionProxyTokensResult = {
  __typename?: 'RevokeConnectionProxyTokensResult';
  errors: Array<RevokeConnectionProxyTokensError>;
  revokedCount?: Maybe<Scalars['Int']['output']>;
  success: Scalars['Boolean']['output'];
};

export enum RevokeMcpConnectionError {
  NotFound = 'NOT_FOUND'
}

export type RevokeMcpConnectionInput = {
  id: Scalars['UUID']['input'];
};

export type RevokeMcpConnectionResult = {
  __typename?: 'RevokeMCPConnectionResult';
  errors: Array<RevokeMcpConnectionError>;
  success: Scalars['Boolean']['output'];
};

export enum RunDagError {
  DagNotFound = 'DAG_NOT_FOUND',
  InvalidConfig = 'INVALID_CONFIG'
}

export type RunDagInput = {
  config: Scalars['JSON']['input'];
  dagId: Scalars['UUID']['input'];
};

export type RunDagResult = {
  __typename?: 'RunDAGResult';
  dag?: Maybe<Dag>;
  dagRun?: Maybe<DagRun>;
  errors: Array<RunDagError>;
  success: Scalars['Boolean']['output'];
};

/** Represents the input for running a pipeline. */
export type RunPipelineInput = {
  config: Scalars['JSON']['input'];
  enableDebugLogs?: InputMaybe<Scalars['Boolean']['input']>;
  enableProfiling?: InputMaybe<Scalars['Boolean']['input']>;
  id: Scalars['UUID']['input'];
  sendMailNotifications?: InputMaybe<Scalars['Boolean']['input']>;
  versionId?: InputMaybe<Scalars['UUID']['input']>;
};

/** Represents the result of running a pipeline. */
export type RunPipelineResult = {
  __typename?: 'RunPipelineResult';
  errors: Array<PipelineError>;
  run?: Maybe<PipelineRun>;
  success: Scalars['Boolean']['output'];
};

export type S3Bucket = {
  __typename?: 'S3Bucket';
  createdAt: Scalars['DateTime']['output'];
  id: Scalars['String']['output'];
  name: Scalars['String']['output'];
  updatedAt: Scalars['DateTime']['output'];
};

/** S3 connection object */
export type S3Connection = Connection & {
  __typename?: 'S3Connection';
  createdAt: Scalars['DateTime']['output'];
  description?: Maybe<Scalars['String']['output']>;
  fields: Array<ConnectionField>;
  id: Scalars['String']['output'];
  name: Scalars['String']['output'];
  permissions: ConnectionPermissions;
  slug: Scalars['String']['output'];
  type: ConnectionType;
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  user?: Maybe<User>;
};

export type S3Object = {
  __typename?: 'S3Object';
  bucket: S3Bucket;
  createdAt: Scalars['DateTime']['output'];
  etag: Scalars['String']['output'];
  filename: Scalars['String']['output'];
  id: Scalars['String']['output'];
  key: Scalars['String']['output'];
  lastModified: Scalars['DateTime']['output'];
  parentKey: Scalars['String']['output'];
  size: Scalars['Int']['output'];
  storageClass: Scalars['String']['output'];
  type: Scalars['String']['output'];
  updatedAt: Scalars['DateTime']['output'];
};

export type S3ObjectPage = {
  __typename?: 'S3ObjectPage';
  items: Array<S3Object>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

/**
 * A SQL query saved by a user in the Data Studio. Saved queries belong to a
 * workspace; their visibility decides which of its members can reach them.
 */
export type SavedQuery = {
  __typename?: 'SavedQuery';
  content: Scalars['String']['output'];
  createdAt: Scalars['DateTime']['output'];
  createdBy?: Maybe<User>;
  description?: Maybe<Scalars['String']['output']>;
  id: Scalars['ID']['output'];
  name: Scalars['String']['output'];
  parameters: Array<SavedQueryParameter>;
  permissions: SavedQueryPermissions;
  /** Stable identifier, unique within the workspace. Generated from the name and left unchanged when the query is renamed. */
  slug: Scalars['String']['output'];
  updatedAt: Scalars['DateTime']['output'];
  visibility: SavedQueryVisibility;
  workspace: Workspace;
};

/** Enum representing the possible orderings for saved queries. */
export enum SavedQueryOrderBy {
  NameAsc = 'NAME_ASC',
  NameDesc = 'NAME_DESC',
  UpdatedAtAsc = 'UPDATED_AT_ASC',
  UpdatedAtDesc = 'UPDATED_AT_DESC'
}

/** A page of saved queries. */
export type SavedQueryPage = {
  __typename?: 'SavedQueryPage';
  items: Array<SavedQuery>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

/** A parameter declared on a saved query. Parameter values are bound safely at execution time. */
export type SavedQueryParameter = {
  __typename?: 'SavedQueryParameter';
  default?: Maybe<Scalars['Generic']['output']>;
  help?: Maybe<Scalars['String']['output']>;
  /** Whether this parameter accepts a list of values of the specified type. */
  multiple: Scalars['Boolean']['output'];
  name: Scalars['String']['output'];
  required: Scalars['Boolean']['output'];
  type: SavedQueryParameterType;
};

/** Input specification for declaring a saved query parameter. */
export type SavedQueryParameterInput = {
  default?: InputMaybe<Scalars['Generic']['input']>;
  help?: InputMaybe<Scalars['String']['input']>;
  multiple?: InputMaybe<Scalars['Boolean']['input']>;
  name: Scalars['String']['input'];
  required?: InputMaybe<Scalars['Boolean']['input']>;
  type: SavedQueryParameterType;
};

/** Supported data types for saved query parameters. */
export enum SavedQueryParameterType {
  Boolean = 'BOOLEAN',
  Date = 'DATE',
  Float = 'FLOAT',
  Integer = 'INTEGER',
  String = 'STRING'
}

/** Permissions of a saved query. */
export type SavedQueryPermissions = {
  __typename?: 'SavedQueryPermissions';
  /** Permission to delete the saved query. */
  delete: Scalars['Boolean']['output'];
  /** Permission to make the saved query public, and take it back to the workspace. Held by its author if they may share publicly in the workspace, workspace admins and organization admins/owners. */
  share: Scalars['Boolean']['output'];
  /** Permission to edit the saved query. */
  update: Scalars['Boolean']['output'];
  /** Permission to move the saved query between private and workspace, and to take a public one straight to private. Held by its author only. */
  updateVisibility: Scalars['Boolean']['output'];
};

/** Who a saved query is visible to. */
export enum SavedQueryVisibility {
  /** Only the author can see, run and edit the query. */
  Private = 'PRIVATE',
  /** Every member of the workspace, plus anyone with the permalink: they can run the query and export its result without logging in, but not read its SQL. */
  Public = 'PUBLIC',
  /** Every member of the workspace can see and run the query. */
  Workspace = 'WORKSPACE'
}

export type SearchResult = {
  score: Scalars['Float']['output'];
};

export enum SetDagRunFavoriteError {
  Invalid = 'INVALID',
  MissingLabel = 'MISSING_LABEL',
  NotFound = 'NOT_FOUND'
}

export type SetDagRunFavoriteInput = {
  id: Scalars['UUID']['input'];
  isFavorite: Scalars['Boolean']['input'];
  label?: InputMaybe<Scalars['String']['input']>;
};

export type SetDagRunFavoriteResult = {
  __typename?: 'SetDAGRunFavoriteResult';
  dagRun?: Maybe<DagRun>;
  errors: Array<SetDagRunFavoriteError>;
  success: Scalars['Boolean']['output'];
};

/** Errors that can occur when setting an attribute. */
export enum SetMetadataAttributeError {
  PermissionDenied = 'PERMISSION_DENIED',
  TargetNotFound = 'TARGET_NOT_FOUND'
}

/** Input to set a custom attribute, empty field for value is accepted */
export type SetMetadataAttributeInput = {
  key: Scalars['String']['input'];
  label?: InputMaybe<Scalars['String']['input']>;
  targetId: Scalars['OpaqueID']['input'];
  value?: InputMaybe<Scalars['JSON']['input']>;
};

export type SetMetadataAttributeResult = {
  __typename?: 'SetMetadataAttributeResult';
  attribute?: Maybe<MetadataAttribute>;
  errors: Array<SetMetadataAttributeError>;
  success: Scalars['Boolean']['output'];
};

/** The SetPasswordError enum represents the possible errors that can occur during the setPassword mutation. */
export enum SetPasswordError {
  /** Indicates that the provided password is invalid. */
  InvalidPassword = 'INVALID_PASSWORD',
  /** Indicates that the provided token is invalid. */
  InvalidToken = 'INVALID_TOKEN',
  /** Indicates that the provided passwords do not match. */
  PasswordMismatch = 'PASSWORD_MISMATCH',
  /** Indicates that the user was not found. */
  UserNotFound = 'USER_NOT_FOUND'
}

/** The SetPasswordInput type represents the input for the setPassword mutation. */
export type SetPasswordInput = {
  /** The new password. */
  password1: Scalars['String']['input'];
  /** The confirmation of the new password. */
  password2: Scalars['String']['input'];
  /** The token for password reset. */
  token: Scalars['String']['input'];
  /** The base64-encoded user ID. */
  uidb64: Scalars['String']['input'];
};

/** The SetPasswordResult type represents the result of the setPassword mutation. */
export type SetPasswordResult = {
  __typename?: 'SetPasswordResult';
  /** The error that occurred during the setPassword mutation. */
  error?: Maybe<SetPasswordError>;
  /** Indicates whether the password was set successfully. */
  success: Scalars['Boolean']['output'];
};

/** Represents a shortcut item in the sidebar. */
export type ShortcutItem = {
  __typename?: 'ShortcutItem';
  id: Scalars['UUID']['output'];
  name: Scalars['String']['output'];
  order: Scalars['Int']['output'];
  url: Scalars['String']['output'];
};

/** Possible errors during signup. */
export enum SignupError {
  /** Self-registration is not enabled. */
  SelfRegistrationDisabled = 'SELF_REGISTRATION_DISABLED'
}

/** Input for self-registration (signup) mutation. */
export type SignupInput = {
  /** Email address for the new account. */
  email: Scalars['String']['input'];
};

/** Result of signup mutation. */
export type SignupResult = {
  __typename?: 'SignupResult';
  /** The list of errors that occurred during the signup process. */
  errors?: Maybe<Array<SignupError>>;
  /** Indicates whether the signup request was successful. */
  success: Scalars['Boolean']['output'];
};

/** Represents the input for stopping a pipeline. */
export type StopPipelineInput = {
  runId: Scalars['UUID']['input'];
};

/** Represents the result of stopping a pipeline. */
export type StopPipelineResult = {
  __typename?: 'StopPipelineResult';
  errors: Array<PipelineError>;
  success: Scalars['Boolean']['output'];
};

/** Subscription details from the Bluesquare Console. */
export type Subscription = {
  __typename?: 'Subscription';
  /** The date when the subscription ends. */
  endDate: Scalars['Date']['output'];
  /** Whether the subscription has expired. */
  isExpired: Scalars['Boolean']['output'];
  /** Whether the subscription ends soon and no renewal has been booked yet. */
  isExpiringSoon: Scalars['Boolean']['output'];
  /**
   * Whether the subscription is in the grace period after expiration.
   * During the grace period, limits are not enforced but a warning is shown.
   */
  isInGracePeriod: Scalars['Boolean']['output'];
  /** Resource limits for this subscription. */
  limits: ResourceCounts;
  /** The subscription plan code (e.g., "openhexa_starter"). */
  planCode: Scalars['String']['output'];
  /** The date when the subscription starts. */
  startDate: Scalars['Date']['output'];
  /** The external subscription ID from the Bluesquare Console. */
  subscriptionId: Scalars['UUID']['output'];
};

/** Represents a Superset instance. */
export type SupersetInstance = {
  __typename?: 'SupersetInstance';
  id: Scalars['UUID']['output'];
  name: Scalars['String']['output'];
  url: Scalars['String']['output'];
};

export type SupersetSource = {
  __typename?: 'SupersetSource';
  dashboardId: Scalars['String']['output'];
  instance: SupersetInstance;
};

/** Superset dashboard source. */
export type SupersetSourceInput = {
  dashboardId: Scalars['String']['input'];
  instanceId: Scalars['UUID']['input'];
};

export type TableColumn = {
  __typename?: 'TableColumn';
  name: Scalars['String']['output'];
  type: Scalars['String']['output'];
};

/** Represents a paginated list of rows from a database table. */
export type TableRowsPage = {
  __typename?: 'TableRowsPage';
  /** Indicates if there is a next page available. */
  hasNextPage: Scalars['Boolean']['output'];
  /** Indicates if there is a previous page available. */
  hasPreviousPage: Scalars['Boolean']['output'];
  /** The rows in the current page. */
  items: Array<Scalars['JSON']['output']>;
  /** The page number of the result. */
  pageNumber: Scalars['Int']['output'];
};

/** A tag is a label. */
export type Tag = {
  __typename?: 'Tag';
  id: Scalars['String']['output'];
  name: Scalars['String']['output'];
};

/** The Team type represents a team in the system. */
export type Team = {
  __typename?: 'Team';
  /** The date when the team was created. */
  createdAt: Scalars['DateTime']['output'];
  /** The unique identifier of the team. */
  id: Scalars['UUID']['output'];
  /** Retrieves the memberships of the team. */
  memberships: MembershipPage;
  /** The name of the team. */
  name: Scalars['String']['output'];
  /** The permissions assigned to the team. */
  permissions: TeamPermissions;
  /** The date when the team was last updated. */
  updatedAt: Scalars['DateTime']['output'];
};


/** The Team type represents a team in the system. */
export type TeamMembershipsArgs = {
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
};

/** The TeamPage type represents a paginated list of teams. */
export type TeamPage = {
  __typename?: 'TeamPage';
  /** The list of teams on the current page. */
  items: Array<Team>;
  /** The current page number. */
  pageNumber: Scalars['Int']['output'];
  /** The total number of items. */
  totalItems: Scalars['Int']['output'];
  /** The total number of pages. */
  totalPages: Scalars['Int']['output'];
};

/** The TeamPermissions type represents the permissions of a team. */
export type TeamPermissions = {
  __typename?: 'TeamPermissions';
  /** Indicates whether the user has permission to create a membership in the team. */
  createMembership: Scalars['Boolean']['output'];
  /** Indicates whether the user has permission to delete the team. */
  delete: Scalars['Boolean']['output'];
  /** Indicates whether the user has permission to update the team. */
  update: Scalars['Boolean']['output'];
};

/** Represents a page of template versions. */
export type TemplateVersionPage = {
  __typename?: 'TemplateVersionPage';
  items: Array<PipelineTemplateVersion>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

/** Represents the input for testing a connection. */
export type TestConnectionInput = {
  /** The fields containing the connection parameters to test. */
  fields: Array<ConnectionFieldInput>;
  /** The type of the connection to test. */
  type: ConnectionType;
  /** The workspace in which the connection is being tested. */
  workspaceSlug: Scalars['String']['input'];
};

/** Represents the result of testing a connection. */
export type TestConnectionResult = {
  __typename?: 'TestConnectionResult';
  errors?: Maybe<Scalars['String']['output']>;
  success: Scalars['Boolean']['output'];
};

export enum UpdateAccessmodAccessibilityAnalysisError {
  NameDuplicate = 'NAME_DUPLICATE',
  NotFound = 'NOT_FOUND'
}

export type UpdateAccessmodAccessibilityAnalysisInput = {
  algorithm?: InputMaybe<AccessmodAccessibilityAnalysisAlgorithm>;
  barrierId?: InputMaybe<Scalars['String']['input']>;
  demId?: InputMaybe<Scalars['String']['input']>;
  healthFacilitiesId?: InputMaybe<Scalars['String']['input']>;
  id: Scalars['String']['input'];
  invertDirection?: InputMaybe<Scalars['Boolean']['input']>;
  knightMove?: InputMaybe<Scalars['Boolean']['input']>;
  landCoverId?: InputMaybe<Scalars['String']['input']>;
  maxTravelTime?: InputMaybe<Scalars['Int']['input']>;
  movingSpeeds?: InputMaybe<Scalars['MovingSpeeds']['input']>;
  name?: InputMaybe<Scalars['String']['input']>;
  stackId?: InputMaybe<Scalars['String']['input']>;
  stackPriorities?: InputMaybe<Scalars['StackPriorities']['input']>;
  transportNetworkId?: InputMaybe<Scalars['String']['input']>;
  waterAllTouched?: InputMaybe<Scalars['Boolean']['input']>;
  waterId?: InputMaybe<Scalars['String']['input']>;
};

export type UpdateAccessmodAccessibilityAnalysisResult = {
  __typename?: 'UpdateAccessmodAccessibilityAnalysisResult';
  analysis?: Maybe<AccessmodAccessibilityAnalysis>;
  errors: Array<UpdateAccessmodAccessibilityAnalysisError>;
  success: Scalars['Boolean']['output'];
};

export enum UpdateAccessmodFilesetError {
  NameDuplicate = 'NAME_DUPLICATE',
  NotFound = 'NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

export type UpdateAccessmodFilesetInput = {
  id: Scalars['String']['input'];
  metadata?: InputMaybe<Scalars['AccessmodFilesetMetadata']['input']>;
  name?: InputMaybe<Scalars['String']['input']>;
};

export type UpdateAccessmodFilesetResult = {
  __typename?: 'UpdateAccessmodFilesetResult';
  errors: Array<UpdateAccessmodFilesetError>;
  fileset?: Maybe<AccessmodFileset>;
  success: Scalars['Boolean']['output'];
};

export enum UpdateAccessmodProjectError {
  NameDuplicate = 'NAME_DUPLICATE',
  NotFound = 'NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

export type UpdateAccessmodProjectInput = {
  description?: InputMaybe<Scalars['String']['input']>;
  id: Scalars['String']['input'];
  name?: InputMaybe<Scalars['String']['input']>;
};

export enum UpdateAccessmodProjectMemberError {
  NotFound = 'NOT_FOUND',
  NotImplemented = 'NOT_IMPLEMENTED',
  PermissionDenied = 'PERMISSION_DENIED'
}

export type UpdateAccessmodProjectMemberInput = {
  id: Scalars['String']['input'];
  mode: PermissionMode;
};

export type UpdateAccessmodProjectMemberResult = {
  __typename?: 'UpdateAccessmodProjectMemberResult';
  errors: Array<UpdateAccessmodProjectMemberError>;
  member?: Maybe<AccessmodProjectMember>;
  success: Scalars['Boolean']['output'];
};

export type UpdateAccessmodProjectResult = {
  __typename?: 'UpdateAccessmodProjectResult';
  errors: Array<UpdateAccessmodProjectError>;
  project?: Maybe<AccessmodProject>;
  success: Scalars['Boolean']['output'];
};

export enum UpdateAccessmodZonalStatisticsError {
  NameDuplicate = 'NAME_DUPLICATE',
  NotFound = 'NOT_FOUND'
}

export type UpdateAccessmodZonalStatisticsInput = {
  boundariesId?: InputMaybe<Scalars['String']['input']>;
  id: Scalars['String']['input'];
  name?: InputMaybe<Scalars['String']['input']>;
  populationId?: InputMaybe<Scalars['String']['input']>;
  timeThresholds?: InputMaybe<Scalars['TimeThresholds']['input']>;
  travelTimesId?: InputMaybe<Scalars['String']['input']>;
};

export type UpdateAccessmodZonalStatisticsResult = {
  __typename?: 'UpdateAccessmodZonalStatisticsResult';
  analysis?: Maybe<AccessmodZonalStatistics>;
  errors: Array<UpdateAccessmodZonalStatisticsError>;
  success: Scalars['Boolean']['output'];
};

/** Represents the error types for updating a connection. */
export enum UpdateConnectionError {
  InvalidProxy = 'INVALID_PROXY',
  InvalidSlug = 'INVALID_SLUG',
  NotFound = 'NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

/** Represents the input for updating a connection. */
export type UpdateConnectionInput = {
  description?: InputMaybe<Scalars['String']['input']>;
  fields?: InputMaybe<Array<ConnectionFieldInput>>;
  id: Scalars['String']['input'];
  name?: InputMaybe<Scalars['String']['input']>;
  proxy?: InputMaybe<ConnectionProxyInput>;
  slug?: InputMaybe<Scalars['String']['input']>;
};

/** Represents the result of updating a connection. */
export type UpdateConnectionResult = {
  __typename?: 'UpdateConnectionResult';
  connection?: Maybe<Connection>;
  errors: Array<UpdateConnectionError>;
  success: Scalars['Boolean']['output'];
};

export enum UpdateDagError {
  Invalid = 'INVALID',
  NotFound = 'NOT_FOUND'
}

export type UpdateDagInput = {
  countries?: InputMaybe<Array<CountryInput>>;
  description?: InputMaybe<Scalars['String']['input']>;
  id: Scalars['UUID']['input'];
  label?: InputMaybe<Scalars['String']['input']>;
  schedule?: InputMaybe<Scalars['String']['input']>;
};

export type UpdateDagResult = {
  __typename?: 'UpdateDAGResult';
  dag?: Maybe<Dag>;
  errors: Array<UpdateDagError>;
  success: Scalars['Boolean']['output'];
};

/** Errors that can occur when updating a dataset. */
export enum UpdateDatasetError {
  DatasetNotFound = 'DATASET_NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED',
  PublicSlugInvalidFormat = 'PUBLIC_SLUG_INVALID_FORMAT',
  PublicSlugLocked = 'PUBLIC_SLUG_LOCKED',
  PublicSlugReserved = 'PUBLIC_SLUG_RESERVED',
  PublicSlugTaken = 'PUBLIC_SLUG_TAKEN'
}

/** Input for updating a dataset. */
export type UpdateDatasetInput = {
  datasetId: Scalars['ID']['input'];
  description?: InputMaybe<Scalars['String']['input']>;
  name?: InputMaybe<Scalars['String']['input']>;
  /** The slug of the dataset's permalink. Requires the `share` permission and cannot be changed once set; derived from the dataset slug when making the dataset public without one. */
  publicSlug?: InputMaybe<Scalars['String']['input']>;
  /** @deprecated Use `visibility`. */
  sharedWithOrganization?: InputMaybe<Scalars['Boolean']['input']>;
  /** Making the dataset PUBLIC, or taking it back, requires the `share` permission. */
  visibility?: InputMaybe<DatasetVisibility>;
};

/** Result of updating a dataset. */
export type UpdateDatasetResult = {
  __typename?: 'UpdateDatasetResult';
  dataset?: Maybe<Dataset>;
  errors: Array<UpdateDatasetError>;
  success: Scalars['Boolean']['output'];
};

/** Errors that can occur when updating a dataset version. */
export enum UpdateDatasetVersionError {
  PermissionDenied = 'PERMISSION_DENIED',
  VersionNotFound = 'VERSION_NOT_FOUND'
}

/** Input for updating a dataset version. */
export type UpdateDatasetVersionInput = {
  changelog?: InputMaybe<Scalars['String']['input']>;
  name?: InputMaybe<Scalars['String']['input']>;
  versionId: Scalars['ID']['input'];
};

/** Result of updating a dataset version. */
export type UpdateDatasetVersionResult = {
  __typename?: 'UpdateDatasetVersionResult';
  errors: Array<UpdateDatasetVersionError>;
  success: Scalars['Boolean']['output'];
  version?: Maybe<DatasetVersion>;
};

/** The UpdateExternalCollaboratorError enum represents the possible errors that can occur during the updateExternalCollaborator mutation. */
export enum UpdateExternalCollaboratorError {
  /** Indicates that the organization was not found. */
  OrganizationNotFound = 'ORGANIZATION_NOT_FOUND',
  /** Indicates that the user does not have permission to update external collaborators. */
  PermissionDenied = 'PERMISSION_DENIED',
  /** Indicates that the user was not found. */
  UserNotFound = 'USER_NOT_FOUND'
}

/** The UpdateExternalCollaboratorInput type represents the input for the updateExternalCollaborator mutation. */
export type UpdateExternalCollaboratorInput = {
  /** The unique identifier of the organization. */
  organizationId: Scalars['UUID']['input'];
  /** The unique identifier of the user who is an external collaborator. */
  userId: Scalars['UUID']['input'];
  /** The list of workspace permissions to update for the external collaborator. */
  workspacePermissions?: InputMaybe<Array<WorkspacePermissionInput>>;
};

/** The UpdateExternalCollaboratorResult type represents the result of the updateExternalCollaborator mutation. */
export type UpdateExternalCollaboratorResult = {
  __typename?: 'UpdateExternalCollaboratorResult';
  /** The list of errors that occurred during the updateExternalCollaborator mutation. */
  errors: Array<UpdateExternalCollaboratorError>;
  /** Indicates whether the updateExternalCollaborator mutation was successful. */
  success: Scalars['Boolean']['output'];
};

export enum UpdateMcpConnectionError {
  NotFound = 'NOT_FOUND',
  OrganizationNotFound = 'ORGANIZATION_NOT_FOUND',
  ToolNotFound = 'TOOL_NOT_FOUND',
  WorkspaceAiDisabled = 'WORKSPACE_AI_DISABLED',
  WorkspaceNotFound = 'WORKSPACE_NOT_FOUND'
}

export type UpdateMcpConnectionInput = {
  id: Scalars['UUID']['input'];
  organizationIds?: InputMaybe<Array<Scalars['UUID']['input']>>;
  tools?: InputMaybe<Array<Scalars['String']['input']>>;
  workspaceSlugs?: InputMaybe<Array<Scalars['String']['input']>>;
};

export type UpdateMcpConnectionResult = {
  __typename?: 'UpdateMCPConnectionResult';
  errors: Array<UpdateMcpConnectionError>;
  mcpConnection?: Maybe<McpConnection>;
  success: Scalars['Boolean']['output'];
};

/** The UpdateMembershipError enum represents the possible errors that can occur during the updateMembership mutation. */
export enum UpdateMembershipError {
  /** Indicates that the provided role is invalid. */
  InvalidRole = 'INVALID_ROLE',
  /** Indicates that the membership was not found. */
  NotFound = 'NOT_FOUND',
  /** Indicates that the user does not have permission to update the membership. */
  PermissionDenied = 'PERMISSION_DENIED'
}

/** The UpdateMembershipInput type represents the input for the updateMembership mutation. */
export type UpdateMembershipInput = {
  /** The unique identifier of the membership to update. */
  id: Scalars['UUID']['input'];
  /** The updated role of the user in the team. */
  role: MembershipRole;
};

/** The UpdateMembershipResult type represents the result of the updateMembership mutation. */
export type UpdateMembershipResult = {
  __typename?: 'UpdateMembershipResult';
  /** The list of errors that occurred during the updateMembership mutation. */
  errors: Array<UpdateMembershipError>;
  /** The updated membership object. */
  membership?: Maybe<Membership>;
  /** Indicates whether the updateMembership mutation was successful. */
  success: Scalars['Boolean']['output'];
};

/** The UpdateOrganizationAiSettingsError enum represents the possible errors that can occur during the updateOrganizationAiSettings mutation. */
export enum UpdateOrganizationAiSettingsError {
  /** Indicates that enabling AI requires provider, model, and api_key to all be set. */
  IncompleteConfig = 'INCOMPLETE_CONFIG',
  /** Indicates that the organization does not exist. */
  NotFound = 'NOT_FOUND',
  /** Indicates that the user does not have permission to update the organization AI settings. */
  PermissionDenied = 'PERMISSION_DENIED'
}

/** The UpdateOrganizationAiSettingsInput type represents the input for the updateOrganizationAiSettings mutation. */
export type UpdateOrganizationAiSettingsInput = {
  /** Indicates the AI API KEY */
  apiKey?: InputMaybe<Scalars['String']['input']>;
  /** Indicates if AI is enabled */
  enabled?: InputMaybe<Scalars['Boolean']['input']>;
  /** Indicates the AI model from the provider used */
  model?: InputMaybe<Scalars['String']['input']>;
  /** The organization whose AI settings are updated. */
  organizationId: Scalars['UUID']['input'];
  /** Indicates the AI provider used */
  provider?: InputMaybe<Scalars['String']['input']>;
};

/** The UpdateOrganizationAiSettingsResult type represents the result of the updateOrganizationAiSettings mutation. */
export type UpdateOrganizationAiSettingsResult = {
  __typename?: 'UpdateOrganizationAiSettingsResult';
  /** The list of errors that occurred during the mutation. */
  errors: Array<UpdateOrganizationAiSettingsError>;
  /** The updated organization object. */
  organization?: Maybe<Organization>;
  /** Indicates whether the update was successful. */
  success: Scalars['Boolean']['output'];
};

/** The UpdateOrganizationError enum represents the possible errors that can occur during the updateOrganization mutation. */
export enum UpdateOrganizationError {
  /** Indicates that the provided logo is in an invalid format. */
  InvalidLogo = 'INVALID_LOGO',
  /** Indicates that the provided short name is invalid (must be max 5 uppercase letters). */
  InvalidShortName = 'INVALID_SHORT_NAME',
  /** Indicates that an organization with the same name already exists. */
  NameDuplicate = 'NAME_DUPLICATE',
  /** Indicates that the organization was not found. */
  NotFound = 'NOT_FOUND',
  /** Indicates that the user does not have permission to update the organization. */
  PermissionDenied = 'PERMISSION_DENIED'
}

/** The UpdateOrganizationInput type represents the input for the updateOrganization mutation. */
export type UpdateOrganizationInput = {
  /** The unique identifier of the organization. */
  id: Scalars['UUID']['input'];
  /** The updated logo of the organization (base64 encoded). */
  logo?: InputMaybe<Scalars['String']['input']>;
  /** The updated name of the organization. */
  name?: InputMaybe<Scalars['String']['input']>;
  /** The updated short name of the organization. */
  shortName?: InputMaybe<Scalars['String']['input']>;
};

/** The UpdateOrganizationMemberError enum represents the possible errors that can occur during the updateOrganizationMember mutation. */
export enum UpdateOrganizationMemberError {
  /** Indicates that the provided role is invalid. */
  InvalidRole = 'INVALID_ROLE',
  /** Indicates that the organization membership was not found. */
  NotFound = 'NOT_FOUND',
  /** Indicates that the user does not have permission to update the organization membership. */
  PermissionDenied = 'PERMISSION_DENIED'
}

/** The UpdateOrganizationMemberInput type represents the input for the updateOrganizationMember mutation. */
export type UpdateOrganizationMemberInput = {
  /** The unique identifier of the organization membership to update. */
  id: Scalars['UUID']['input'];
  /** The updated role of the user in the organization. */
  role: OrganizationMembershipRole;
  /** The list of workspace permissions to update for the user. */
  workspacePermissions?: InputMaybe<Array<WorkspacePermissionInput>>;
};

/** The UpdateOrganizationMemberResult type represents the result of the updateOrganizationMember mutation. */
export type UpdateOrganizationMemberResult = {
  __typename?: 'UpdateOrganizationMemberResult';
  /** The list of errors that occurred during the updateOrganizationMember mutation. */
  errors: Array<UpdateOrganizationMemberError>;
  /** The updated organization membership object. */
  membership?: Maybe<OrganizationMembership>;
  /** Indicates whether the updateOrganizationMember mutation was successful. */
  success: Scalars['Boolean']['output'];
};

/** The UpdateOrganizationResult type represents the result of the updateOrganization mutation. */
export type UpdateOrganizationResult = {
  __typename?: 'UpdateOrganizationResult';
  /** The list of errors that occurred during the updateOrganization mutation. */
  errors: Array<UpdateOrganizationError>;
  /** The updated organization object. */
  organization?: Maybe<Organization>;
  /** Indicates whether the updateOrganization mutation was successful. */
  success: Scalars['Boolean']['output'];
};

/** The UpdateOrganizationSubscriptionError enum represents the possible errors that can occur. */
export enum UpdateOrganizationSubscriptionError {
  /** Indicates that the organization was not found. */
  NotFound = 'NOT_FOUND',
  /** Indicates that the user does not have permission to update the organization subscription. */
  PermissionDenied = 'PERMISSION_DENIED'
}

/**
 * The UpdateOrganizationSubscriptionInput type represents the input for updating organization subscription.
 * Used by the Bluesquare Console to update subscription when it changes.
 *
 * Behavior: If a subscription with the given subscriptionId exists, it will be updated.
 * Otherwise, a new subscription record will be created (used for downgrades/renewals).
 */
export type UpdateOrganizationSubscriptionInput = {
  /** The resource limits for the organization. */
  limits: ResourceCountsInput;
  /** The unique identifier of the organization. */
  organizationId: Scalars['UUID']['input'];
  /** The updated subscription plan code. */
  planCode: Scalars['String']['input'];
  /** The subscription end date. */
  subscriptionEndDate: Scalars['Date']['input'];
  /**
   * The external subscription ID from the Bluesquare Console.
   * Used as lookup key - if exists, update; if not, create new record.
   */
  subscriptionId: Scalars['UUID']['input'];
  /** The subscription start date. */
  subscriptionStartDate: Scalars['Date']['input'];
};

/** The UpdateOrganizationSubscriptionResult type represents the result of the updateOrganizationSubscription mutation. */
export type UpdateOrganizationSubscriptionResult = {
  __typename?: 'UpdateOrganizationSubscriptionResult';
  /** The list of errors that occurred during the updateOrganizationSubscription mutation. */
  errors: Array<UpdateOrganizationSubscriptionError>;
  /** The updated organization object. */
  organization?: Maybe<Organization>;
  /** Indicates whether the updateOrganizationSubscription mutation was successful. */
  success: Scalars['Boolean']['output'];
};

/** Enum representing the possible errors that can occur when updating a pipeline. */
export enum UpdatePipelineError {
  InvalidConfig = 'INVALID_CONFIG',
  MissingVersionConfig = 'MISSING_VERSION_CONFIG',
  NotFound = 'NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED',
  PipelineVersionNotFound = 'PIPELINE_VERSION_NOT_FOUND'
}

/** Represents the result of updating a pipeline heartbeat. */
export type UpdatePipelineHeartbeatResult = {
  __typename?: 'UpdatePipelineHeartbeatResult';
  errors: Array<PipelineError>;
  success: Scalars['Boolean']['output'];
};

/** Represents the input for updating a pipeline. */
export type UpdatePipelineInput = {
  autoUpdateFromTemplate?: InputMaybe<Scalars['Boolean']['input']>;
  config?: InputMaybe<Scalars['JSON']['input']>;
  description?: InputMaybe<Scalars['String']['input']>;
  functionalType?: InputMaybe<PipelineFunctionalType>;
  id: Scalars['UUID']['input'];
  name?: InputMaybe<Scalars['String']['input']>;
  schedule?: InputMaybe<Scalars['String']['input']>;
  scheduledPipelineVersionId?: InputMaybe<Scalars['UUID']['input']>;
  tags?: InputMaybe<Array<Scalars['String']['input']>>;
  webhookEnabled?: InputMaybe<Scalars['Boolean']['input']>;
};

/** Represents the input for updating the progress of a pipeline. */
export type UpdatePipelineProgressInput = {
  percent: Scalars['Int']['input'];
};

/** Represents the result of updating the progress of a pipeline. */
export type UpdatePipelineProgressResult = {
  __typename?: 'UpdatePipelineProgressResult';
  errors: Array<PipelineError>;
  success: Scalars['Boolean']['output'];
};

/** Represents the input for updating a recipient. */
export type UpdatePipelineRecipientInput = {
  notificationLevel: PipelineNotificationLevel;
  recipientId: Scalars['UUID']['input'];
};

export type UpdatePipelineRecipientResult = {
  __typename?: 'UpdatePipelineRecipientResult';
  errors: Array<PipelineRecipientError>;
  recipient?: Maybe<PipelineRecipient>;
  success: Scalars['Boolean']['output'];
};

/** Represents the result of updating a pipeline. */
export type UpdatePipelineResult = {
  __typename?: 'UpdatePipelineResult';
  details?: Maybe<Scalars['String']['output']>;
  errors: Array<UpdatePipelineError>;
  pipeline?: Maybe<Pipeline>;
  success: Scalars['Boolean']['output'];
};

/** Enum representing the possible errors that can occur when updating a pipeline version. */
export enum UpdatePipelineVersionError {
  InvalidConfig = 'INVALID_CONFIG',
  NotFound = 'NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

/** Represents the input for updating a pipeline version. */
export type UpdatePipelineVersionInput = {
  config?: InputMaybe<Scalars['JSON']['input']>;
  description?: InputMaybe<Scalars['String']['input']>;
  externalLink?: InputMaybe<Scalars['URL']['input']>;
  id: Scalars['UUID']['input'];
  name?: InputMaybe<Scalars['String']['input']>;
};

/** Represents the result of updating a pipeline version. */
export type UpdatePipelineVersionResult = {
  __typename?: 'UpdatePipelineVersionResult';
  errors: Array<UpdatePipelineVersionError>;
  pipelineVersion?: Maybe<PipelineVersion>;
  success: Scalars['Boolean']['output'];
};

/** Errors that can occur when updating a saved query. */
export enum UpdateSavedQueryError {
  InvalidParameters = 'INVALID_PARAMETERS',
  InvalidTemplate = 'INVALID_TEMPLATE',
  PermissionDenied = 'PERMISSION_DENIED',
  SavedQueryNotFound = 'SAVED_QUERY_NOT_FOUND',
  /** The new version could not be recorded, so no change was saved. Retrying is safe. */
  VersioningUnavailable = 'VERSIONING_UNAVAILABLE'
}

/** Input for updating a saved query. */
export type UpdateSavedQueryInput = {
  content?: InputMaybe<Scalars['String']['input']>;
  description?: InputMaybe<Scalars['String']['input']>;
  id: Scalars['ID']['input'];
  name?: InputMaybe<Scalars['String']['input']>;
  /** Parameter definitions for the query. Omit or pass null to keep current parameters, or pass [] to remove all parameters. */
  parameters?: InputMaybe<Array<SavedQueryParameterInput>>;
  /** Only the author may change this, except that the author, workspace admins and organization admins may make a query PUBLIC or take a public one back to WORKSPACE; PERMISSION_DENIED otherwise. */
  visibility?: InputMaybe<SavedQueryVisibility>;
};

/** Result of updating a saved query. */
export type UpdateSavedQueryResult = {
  __typename?: 'UpdateSavedQueryResult';
  errors: Array<UpdateSavedQueryError>;
  savedQuery?: Maybe<SavedQuery>;
  success: Scalars['Boolean']['output'];
};

/** The UpdateTeamError enum represents the possible errors that can occur during the updateTeam mutation. */
export enum UpdateTeamError {
  /** Indicates that a team with the same name already exists. */
  NameDuplicate = 'NAME_DUPLICATE',
  /** Indicates that the team was not found. */
  NotFound = 'NOT_FOUND',
  /** Indicates that the user does not have permission to update the team. */
  PermissionDenied = 'PERMISSION_DENIED'
}

/** The UpdateTeamInput type represents the input for the updateTeam mutation. */
export type UpdateTeamInput = {
  /** The unique identifier of the team to update. */
  id: Scalars['UUID']['input'];
  /** The updated name of the team. */
  name?: InputMaybe<Scalars['String']['input']>;
};

/** The UpdateTeamResult type represents the result of the updateTeam mutation. */
export type UpdateTeamResult = {
  __typename?: 'UpdateTeamResult';
  /** The list of errors that occurred during the updateTeam mutation. */
  errors: Array<UpdateTeamError>;
  /** Indicates whether the updateTeam mutation was successful. */
  success: Scalars['Boolean']['output'];
  /** The updated team object. */
  team?: Maybe<Team>;
};

/** Enum representing the possible errors that can occur when updating a template. */
export enum UpdateTemplateError {
  InvalidConfig = 'INVALID_CONFIG',
  NotFound = 'NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

/** Represents the input for updating a template. */
export type UpdateTemplateInput = {
  config?: InputMaybe<Scalars['JSON']['input']>;
  description?: InputMaybe<Scalars['String']['input']>;
  functionalType?: InputMaybe<PipelineFunctionalType>;
  id: Scalars['UUID']['input'];
  name?: InputMaybe<Scalars['String']['input']>;
  tags?: InputMaybe<Array<Scalars['String']['input']>>;
};

/** Represents the result of updating a template. */
export type UpdateTemplateResult = {
  __typename?: 'UpdateTemplateResult';
  errors: Array<UpdateTemplateError>;
  success: Scalars['Boolean']['output'];
  template?: Maybe<PipelineTemplate>;
};

/** Enum representing the possible errors that can occur when updating a template version. */
export enum UpdateTemplateVersionError {
  NotFound = 'NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

/** Represents the input for updating a template version. */
export type UpdateTemplateVersionInput = {
  changelog?: InputMaybe<Scalars['String']['input']>;
  documentation?: InputMaybe<Scalars['String']['input']>;
  id: Scalars['UUID']['input'];
  name?: InputMaybe<Scalars['String']['input']>;
};

/** Represents the result of updating a template version. */
export type UpdateTemplateVersionResult = {
  __typename?: 'UpdateTemplateVersionResult';
  errors: Array<UpdateTemplateVersionError>;
  success: Scalars['Boolean']['output'];
  templateVersion?: Maybe<PipelineTemplateVersion>;
};

/** The UpdateUserError enum represents the possible errors that can occur during the updateUser mutation. */
export enum UpdateUserError {
  /** Indicates that the provided language is invalid. */
  InvalidLanguage = 'INVALID_LANGUAGE',
  /** Indicates that the user does not have permission to update their profile. */
  PermissionDenied = 'PERMISSION_DENIED'
}

/** The UpdateUserInput type represents the input for the updateUser mutation. */
export type UpdateUserInput = {
  /** The updated first name of the user. */
  firstName?: InputMaybe<Scalars['String']['input']>;
  /** The updated language preference of the user. */
  language?: InputMaybe<Scalars['String']['input']>;
  /** The updated last name of the user. */
  lastName?: InputMaybe<Scalars['String']['input']>;
};

/** The UpdateUserResult type represents the result of the updateUser mutation. */
export type UpdateUserResult = {
  __typename?: 'UpdateUserResult';
  /** The list of errors that occurred during the updateUser mutation. */
  errors: Array<UpdateUserError>;
  /** Indicates whether the user update was successful. */
  success: Scalars['Boolean']['output'];
  /** The updated user object. */
  user?: Maybe<User>;
};

/** Represents the error message for a web app update. */
export enum UpdateWebappError {
  InvalidUrl = 'INVALID_URL',
  PermissionDenied = 'PERMISSION_DENIED',
  SaveFailed = 'SAVE_FAILED',
  SubdomainAlreadyTaken = 'SUBDOMAIN_ALREADY_TAKEN',
  SubdomainHasDots = 'SUBDOMAIN_HAS_DOTS',
  SubdomainInvalidFormat = 'SUBDOMAIN_INVALID_FORMAT',
  SubdomainNotLowercase = 'SUBDOMAIN_NOT_LOWERCASE',
  SubdomainRequired = 'SUBDOMAIN_REQUIRED',
  SubdomainReserved = 'SUBDOMAIN_RESERVED',
  SubdomainTooShort = 'SUBDOMAIN_TOO_SHORT',
  SupersetInstanceNotFound = 'SUPERSET_INSTANCE_NOT_FOUND',
  SupersetNotConfigured = 'SUPERSET_NOT_CONFIGURED',
  TypeMismatch = 'TYPE_MISMATCH',
  VersionNotFound = 'VERSION_NOT_FOUND',
  WebappsNotConfigured = 'WEBAPPS_NOT_CONFIGURED',
  WebappNotFound = 'WEBAPP_NOT_FOUND'
}

/** Represents the input for updating a web app. */
export type UpdateWebappInput = {
  allowedOperations?: InputMaybe<Array<WebappOperationScope>>;
  commitMessage?: InputMaybe<Scalars['String']['input']>;
  description?: InputMaybe<Scalars['String']['input']>;
  files?: InputMaybe<Array<WebappFileInput>>;
  filesToDelete?: InputMaybe<Array<Scalars['String']['input']>>;
  icon?: InputMaybe<Scalars['String']['input']>;
  id: Scalars['UUID']['input'];
  isPublic?: InputMaybe<Scalars['Boolean']['input']>;
  name?: InputMaybe<Scalars['String']['input']>;
  publishedVersionId?: InputMaybe<Scalars['String']['input']>;
  source?: InputMaybe<UpdateWebappSourceInput>;
  subdomain?: InputMaybe<Scalars['String']['input']>;
};

/** Represents the result of updating a web app. */
export type UpdateWebappResult = {
  __typename?: 'UpdateWebappResult';
  errors: Array<UpdateWebappError>;
  success: Scalars['Boolean']['output'];
  webapp?: Maybe<Webapp>;
};

/** Source update for a webapp - exactly one field must be provided. */
export type UpdateWebappSourceInput =
  { iframe: IframeSourceInput; superset?: never; }
  |  { iframe?: never; superset: SupersetSourceInput; };

/** Enum representing the possible errors that can occur when updating a workspace. */
export enum UpdateWorkspaceError {
  InvalidTag = 'INVALID_TAG',
  NotFound = 'NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

/** Represents the input for updating a workspace. */
export type UpdateWorkspaceInput = {
  aiEnabled?: InputMaybe<Scalars['Boolean']['input']>;
  configuration?: InputMaybe<Scalars['JSON']['input']>;
  countries?: InputMaybe<Array<CountryInput>>;
  description?: InputMaybe<Scalars['String']['input']>;
  dockerImage?: InputMaybe<Scalars['String']['input']>;
  name?: InputMaybe<Scalars['String']['input']>;
  publicFilesEnabled?: InputMaybe<Scalars['Boolean']['input']>;
  slug: Scalars['String']['input'];
  tags?: InputMaybe<Array<Scalars['String']['input']>>;
};

/** Enum representing the possible errors that can occur when updating a workspace member. */
export enum UpdateWorkspaceMemberError {
  MembershipNotFound = 'MEMBERSHIP_NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

/** Represents the input for updating a workspace member. */
export type UpdateWorkspaceMemberInput = {
  membershipId: Scalars['UUID']['input'];
  role: WorkspaceMembershipRole;
};

/** Represents the result of updating a workspace member. */
export type UpdateWorkspaceMemberResult = {
  __typename?: 'UpdateWorkspaceMemberResult';
  errors: Array<UpdateWorkspaceMemberError>;
  success: Scalars['Boolean']['output'];
  workspaceMembership?: Maybe<WorkspaceMembership>;
};

/** Represents the result of updating a workspace. */
export type UpdateWorkspaceResult = {
  __typename?: 'UpdateWorkspaceResult';
  errors: Array<UpdateWorkspaceError>;
  success: Scalars['Boolean']['output'];
  workspace?: Maybe<Workspace>;
};

/** Enum representing the possible errors that can occur when upgrading a pipeline version from the latest template version. */
export enum UpgradePipelineVersionFromTemplateError {
  NoNewTemplateVersionAvailable = 'NO_NEW_TEMPLATE_VERSION_AVAILABLE',
  PipelineNotFound = 'PIPELINE_NOT_FOUND',
  PipelineNotFromTemplate = 'PIPELINE_NOT_FROM_TEMPLATE'
}

/** Represents the input for upgrading a pipeline version from the latest template version. */
export type UpgradePipelineVersionFromTemplateInput = {
  pipelineId: Scalars['UUID']['input'];
};

/** Represents the result of upgrading a pipeline version from the latest template version. */
export type UpgradePipelineVersionFromTemplateResult = {
  __typename?: 'UpgradePipelineVersionFromTemplateResult';
  errors: Array<UpgradePipelineVersionFromTemplateError>;
  pipelineVersion?: Maybe<PipelineVersion>;
  success: Scalars['Boolean']['output'];
};

/** Represents the input for uploading a pipeline. */
export type UploadPipelineInput = {
  /** @deprecated Use 'pipelineCode' field instead */
  code?: InputMaybe<Scalars['String']['input']>;
  config?: InputMaybe<Scalars['JSON']['input']>;
  description?: InputMaybe<Scalars['String']['input']>;
  externalLink?: InputMaybe<Scalars['URL']['input']>;
  files?: InputMaybe<Array<PipelineFileInput>>;
  functionalType?: InputMaybe<PipelineFunctionalType>;
  name?: InputMaybe<Scalars['String']['input']>;
  parameters?: InputMaybe<Array<ParameterInput>>;
  pipelineCode?: InputMaybe<Scalars['String']['input']>;
  tags?: InputMaybe<Array<Scalars['String']['input']>>;
  timeout?: InputMaybe<Scalars['Int']['input']>;
  workspaceSlug: Scalars['String']['input'];
  zipfile?: InputMaybe<Scalars['String']['input']>;
};

/** Represents the result of uploading a pipeline. */
export type UploadPipelineResult = {
  __typename?: 'UploadPipelineResult';
  details?: Maybe<Scalars['String']['output']>;
  errors: Array<PipelineError>;
  pipelineVersion?: Maybe<PipelineVersion>;
  success: Scalars['Boolean']['output'];
};

export type UploadPipelineRunProfileInput = {
  profile: Scalars['String']['input'];
};

/** Represents the result of uploading the profile of a pipeline run. */
export type UploadPipelineRunProfileResult = {
  __typename?: 'UploadPipelineRunProfileResult';
  errors: Array<PipelineError>;
  success: Scalars['Boolean']['output'];
};

/** The User type represents a user in the system. */
export type User = {
  __typename?: 'User';
  /** Whether the user has consented to product analytics tracking. */
  analyticsEnabled: Scalars['Boolean']['output'];
  /** The avatar of the user. */
  avatar: Avatar;
  /** The date when the user joined the system. */
  dateJoined: Scalars['DateTime']['output'];
  /** The display name of the user. */
  displayName: Scalars['String']['output'];
  /** The email address of the user. */
  email: Scalars['String']['output'];
  /** The first name of the user. */
  firstName?: Maybe<Scalars['String']['output']>;
  /** The unique identifier of the user. */
  id: Scalars['UUID']['output'];
  /** The language preference of the user. */
  language: Scalars['String']['output'];
  /** The date of the user's last login, only given to the user themselves. */
  lastLogin?: Maybe<Scalars['DateTime']['output']>;
  /** The last name of the user. */
  lastName?: Maybe<Scalars['String']['output']>;
};

/** The VerifyDeviceError enum represents the possible errors that can occur during the verifyDevice mutation. */
export enum VerifyDeviceError {
  InvalidOtp = 'INVALID_OTP',
  NoDevice = 'NO_DEVICE'
}

/** The VerifyDeviceInput type represents the input for the verifyDevice mutation. */
export type VerifyDeviceInput = {
  token?: InputMaybe<Scalars['String']['input']>;
};

/** The VerifyDeviceResult type represents the result of the verifyDevice mutation. */
export type VerifyDeviceResult = {
  __typename?: 'VerifyDeviceResult';
  errors?: Maybe<Array<VerifyDeviceError>>;
  success: Scalars['Boolean']['output'];
};

export enum VerifyTwoFactorLoginError {
  InvalidOtp = 'INVALID_OTP',
  NoDevice = 'NO_DEVICE'
}

export type VerifyTwoFactorLoginInput = {
  token: Scalars['String']['input'];
};

export type VerifyTwoFactorLoginResult = {
  __typename?: 'VerifyTwoFactorLoginResult';
  errors?: Maybe<Array<VerifyTwoFactorLoginError>>;
  success: Scalars['Boolean']['output'];
};

export type WhoBoundary = {
  __typename?: 'WHOBoundary';
  administrative_level: Scalars['Int']['output'];
  country: Country;
  extent: Scalars['String']['output'];
  id: Scalars['String']['output'];
  name: Scalars['String']['output'];
  parent?: Maybe<Scalars['String']['output']>;
};

export type WhoInfo = {
  __typename?: 'WHOInfo';
  defaultCRS: Scalars['Int']['output'];
  region?: Maybe<WhoRegion>;
  simplifiedExtent?: Maybe<Scalars['SimplifiedExtentType']['output']>;
};

export type WhoRegion = {
  __typename?: 'WHORegion';
  code: Scalars['String']['output'];
  name: Scalars['String']['output'];
};

/** Represents a web app. */
export type Webapp = {
  __typename?: 'Webapp';
  allowedOperations: Array<WebappOperationScope>;
  assistantConversations: Array<AssistantConversation>;
  commitDiff?: Maybe<WebappCommitDiff>;
  createdBy: User;
  description?: Maybe<Scalars['String']['output']>;
  files?: Maybe<Array<FileNode>>;
  icon?: Maybe<Scalars['String']['output']>;
  id: Scalars['UUID']['output'];
  isFavorite: Scalars['Boolean']['output'];
  isPublic: Scalars['Boolean']['output'];
  isShortcut: Scalars['Boolean']['output'];
  name: Scalars['String']['output'];
  permissions: WebappPermissions;
  pointsToOpenhexaWebapp: Scalars['Boolean']['output'];
  previewUrl: Scalars['String']['output'];
  serveUrl: Scalars['String']['output'];
  showPoweredBy: Scalars['Boolean']['output'];
  slug: Scalars['String']['output'];
  source: WebappSource;
  subdomain: Scalars['String']['output'];
  type: WebappType;
  url: Scalars['String']['output'];
  versions?: Maybe<WebappVersionsPage>;
  workspace: Workspace;
};


/** Represents a web app. */
export type WebappCommitDiffArgs = {
  ref: Scalars['String']['input'];
};


/** Represents a web app. */
export type WebappFilesArgs = {
  includeBinaryContent?: InputMaybe<Scalars['Boolean']['input']>;
  ref?: InputMaybe<Scalars['String']['input']>;
};


/** Represents a web app. */
export type WebappVersionsArgs = {
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
};

export type WebappCommitDiff = {
  __typename?: 'WebappCommitDiff';
  authorEmail: Scalars['String']['output'];
  authorName: Scalars['String']['output'];
  date: Scalars['DateTime']['output'];
  id: Scalars['String']['output'];
  message: Scalars['String']['output'];
  rawDiff: Scalars['String']['output'];
};

/**
 * A file to write to a webapp's git repository.
 *
 * `content` is interpreted according to `encoding`:
 *   * TEXT (default)  — content is a UTF-8 string; suitable for hand-written or AI-generated code.
 *   * BASE64          — content is base64-encoded raw bytes; required for binary files (images, fonts, …).
 */
export type WebappFileInput = {
  content: Scalars['String']['input'];
  encoding?: InputMaybe<FileEncoding>;
  path: Scalars['String']['input'];
};

export enum WebappOperationScope {
  DatabaseRead = 'DATABASE_READ',
  DatasetsRead = 'DATASETS_READ',
  DatasetsWrite = 'DATASETS_WRITE',
  FilesRead = 'FILES_READ',
  FilesWrite = 'FILES_WRITE',
  PipelinesRead = 'PIPELINES_READ',
  PipelinesRun = 'PIPELINES_RUN',
  UserRead = 'USER_READ'
}

/** Represents the permissions for a web app. */
export type WebappPermissions = {
  __typename?: 'WebappPermissions';
  delete: Scalars['Boolean']['output'];
  share: Scalars['Boolean']['output'];
  update: Scalars['Boolean']['output'];
};

export type WebappSource = GitSource | IframeSource | SupersetSource;

/** Source configuration for a webapp - exactly one field must be provided. */
export type WebappSourceInput =
  { iframe: IframeSourceInput; static?: never; superset?: never; }
  |  { iframe?: never; static: Array<WebappFileInput>; superset?: never; }
  |  { iframe?: never; static?: never; superset: SupersetSourceInput; };

/** Represents the type of a web app. */
export enum WebappType {
  Iframe = 'IFRAME',
  Static = 'STATIC',
  Superset = 'SUPERSET'
}

export type WebappVersion = {
  __typename?: 'WebappVersion';
  authorEmail: Scalars['String']['output'];
  authorName: Scalars['String']['output'];
  date: Scalars['DateTime']['output'];
  id: Scalars['String']['output'];
  message: Scalars['String']['output'];
};

export type WebappVersionsPage = {
  __typename?: 'WebappVersionsPage';
  items: Array<WebappVersion>;
  page: Scalars['Int']['output'];
};

/** Represents a page of webapps. */
export type WebappsPage = {
  __typename?: 'WebappsPage';
  items: Array<Webapp>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

/** Represents a workspace. A workspace is a shared environment where users can collaborate on data projects. */
export type Workspace = {
  __typename?: 'Workspace';
  aiAvailable: Scalars['Boolean']['output'];
  aiEnabled: Scalars['Boolean']['output'];
  assistantConversations: Array<AssistantConversation>;
  /** File storage of the workspace represented as a bucket */
  bucket: Bucket;
  configuration: Scalars['JSON']['output'];
  connections: Array<Connection>;
  countries: Array<Country>;
  createdAt: Scalars['DateTime']['output'];
  createdBy: User;
  currentMembership?: Maybe<WorkspaceMembership>;
  database: Database;
  /**
   * Whether the workspace database has open connections, which prevent copying
   * it. Null if the user cannot duplicate the workspace.
   */
  databaseInUse?: Maybe<Scalars['Boolean']['output']>;
  /** Linked datasets of the workspace */
  datasets: DatasetLinkPage;
  description?: Maybe<Scalars['String']['output']>;
  dockerImage?: Maybe<Scalars['String']['output']>;
  invitations: WorkspaceInvitationPage;
  members: WorkspaceMembershipPage;
  name: Scalars['String']['output'];
  organization: Organization;
  permissions: WorkspacePermissions;
  pipelineLastRunStatuses: Array<PipelineRunStatus>;
  pipelineTags: Array<Scalars['String']['output']>;
  pipelineTemplateTags: Array<Scalars['String']['output']>;
  publicFiles?: Maybe<WorkspacePublicFiles>;
  /** The saved queries of the workspace. */
  savedQueries: SavedQueryPage;
  shortcuts: Array<ShortcutItem>;
  slug: Scalars['String']['output'];
  tags: Array<Tag>;
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  webappsEnabled: Scalars['Boolean']['output'];
};


/** Represents a workspace. A workspace is a shared environment where users can collaborate on data projects. */
export type WorkspaceDatasetsArgs = {
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
  pinned?: InputMaybe<Scalars['Boolean']['input']>;
  query?: InputMaybe<Scalars['String']['input']>;
};


/** Represents a workspace. A workspace is a shared environment where users can collaborate on data projects. */
export type WorkspaceInvitationsArgs = {
  includeAccepted?: InputMaybe<Scalars['Boolean']['input']>;
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
};


/** Represents a workspace. A workspace is a shared environment where users can collaborate on data projects. */
export type WorkspaceMembersArgs = {
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
};


/** Represents a workspace. A workspace is a shared environment where users can collaborate on data projects. */
export type WorkspaceSavedQueriesArgs = {
  orderBy?: SavedQueryOrderBy;
  page?: InputMaybe<Scalars['Int']['input']>;
  perPage?: InputMaybe<Scalars['Int']['input']>;
  query?: InputMaybe<Scalars['String']['input']>;
};

/**
 * A resource that can be copied when duplicating a workspace. The workspace
 * itself is always created.
 */
export enum WorkspaceCopyResource {
  Connections = 'CONNECTIONS',
  Database = 'DATABASE',
  Datasets = 'DATASETS',
  Files = 'FILES',
  Pipelines = 'PIPELINES',
  Webapps = 'WEBAPPS'
}

/** A workspace duplication, run in the background. */
export type WorkspaceCopyRun = {
  __typename?: 'WorkspaceCopyRun';
  createdAt: Scalars['DateTime']['output'];
  /** Why the run failed, if it did. */
  error?: Maybe<Scalars['String']['output']>;
  finishedAt?: Maybe<Scalars['DateTime']['output']>;
  id: Scalars['UUID']['output'];
  /** Whether connection secrets are copied, or left empty in the new workspace. */
  includeConnectionSecrets: Scalars['Boolean']['output'];
  /**
   * Timestamped progress lines, appended while the run is going. Pass the
   * previous `nextOffset` as `offset` to get only the lines added since.
   */
  logs: WorkspaceCopyRunLogs;
  /** The workspace being copied, if the user can still see it. */
  sourceWorkspace?: Maybe<Workspace>;
  sourceWorkspaceSlug: Scalars['String']['output'];
  startedAt?: Maybe<Scalars['DateTime']['output']>;
  status: WorkspaceCopyRunStatus;
  /** The run's steps, in the order they are run. */
  steps: Array<WorkspaceCopyStep>;
  /** Name requested for the new workspace. */
  targetWorkspaceName: Scalars['String']['output'];
  /** What the user should check or redo by hand, once the run is over. */
  warnings: Array<Scalars['String']['output']>;
  /** The workspace created by the run, once it exists. */
  workspace?: Maybe<Workspace>;
};


/** A workspace duplication, run in the background. */
export type WorkspaceCopyRunLogsArgs = {
  offset?: InputMaybe<Scalars['Int']['input']>;
};

export type WorkspaceCopyRunLogs = {
  __typename?: 'WorkspaceCopyRunLogs';
  /** Offset to pass next time to receive only newer lines. */
  nextOffset: Scalars['Int']['output'];
  /** Log text from the requested offset onwards, in whole lines. */
  text: Scalars['String']['output'];
};

export enum WorkspaceCopyRunStatus {
  Failed = 'FAILED',
  Queued = 'QUEUED',
  Running = 'RUNNING',
  Success = 'SUCCESS',
  SuccessWithErrors = 'SUCCESS_WITH_ERRORS'
}

export type WorkspaceCopyStep = {
  __typename?: 'WorkspaceCopyStep';
  name: WorkspaceCopyStepName;
  status: WorkspaceCopyStepStatus;
};

/**
 * A step of a workspace duplication: creating the workspace, then copying each
 * selected resource.
 */
export enum WorkspaceCopyStepName {
  Connections = 'CONNECTIONS',
  Database = 'DATABASE',
  Datasets = 'DATASETS',
  Files = 'FILES',
  Pipelines = 'PIPELINES',
  Webapps = 'WEBAPPS',
  Workspace = 'WORKSPACE'
}

export enum WorkspaceCopyStepStatus {
  /** The run stopped during this step. */
  Failed = 'FAILED',
  Pending = 'PENDING',
  Running = 'RUNNING',
  Success = 'SUCCESS',
  /** Some items could not be copied. */
  SuccessWithErrors = 'SUCCESS_WITH_ERRORS',
  SuccessWithWarnings = 'SUCCESS_WITH_WARNINGS'
}

/** Represents an invitation to join a workspace. */
export type WorkspaceInvitation = {
  __typename?: 'WorkspaceInvitation';
  createdAt: Scalars['DateTime']['output'];
  email: Scalars['String']['output'];
  id: Scalars['UUID']['output'];
  invitedBy?: Maybe<User>;
  role: WorkspaceMembershipRole;
  status: WorkspaceInvitationStatus;
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  workspace: Workspace;
};

/** The WorkspaceInvitationInput type represents a workspace invitation within an organization member invitation. */
export type WorkspaceInvitationInput = {
  /** The role of the user in the workspace. */
  role: WorkspaceMembershipRole;
  /** The name of the workspace to invite the user to. */
  workspaceName: Scalars['String']['input'];
  /** The slug of the workspace to invite the user to. */
  workspaceSlug: Scalars['String']['input'];
};

/** Represents a page of workspace invitations. */
export type WorkspaceInvitationPage = {
  __typename?: 'WorkspaceInvitationPage';
  items: Array<WorkspaceInvitation>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

/** Represents the status of a workspace invitation. */
export enum WorkspaceInvitationStatus {
  Accepted = 'ACCEPTED',
  Declined = 'DECLINED',
  Pending = 'PENDING'
}

/** Represents a membership in a workspace. */
export type WorkspaceMembership = {
  __typename?: 'WorkspaceMembership';
  createdAt: Scalars['DateTime']['output'];
  id: Scalars['UUID']['output'];
  organizationMembership?: Maybe<OrganizationMembership>;
  role: WorkspaceMembershipRole;
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  user: User;
  workspace: Workspace;
};

/** Represents a page of workspace memberships. */
export type WorkspaceMembershipPage = {
  __typename?: 'WorkspaceMembershipPage';
  items: Array<WorkspaceMembership>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

/** Represents the role of a workspace membership. */
export enum WorkspaceMembershipRole {
  Admin = 'ADMIN',
  Editor = 'EDITOR',
  Viewer = 'VIEWER'
}

/** Represents a page of workspaces. */
export type WorkspacePage = {
  __typename?: 'WorkspacePage';
  items: Array<Workspace>;
  pageNumber: Scalars['Int']['output'];
  totalItems: Scalars['Int']['output'];
  totalPages: Scalars['Int']['output'];
};

/** The WorkspacePermissionInput type represents workspace permission updates for an existing organization member. */
export type WorkspacePermissionInput = {
  /** The role of the user in the workspace. If null, the user will be removed from the workspace. */
  role?: InputMaybe<WorkspaceMembershipRole>;
  /** The slug of the workspace to update permissions for. */
  workspaceSlug: Scalars['String']['input'];
};

/** Represents the permissions of a workspace. */
export type WorkspacePermissions = {
  __typename?: 'WorkspacePermissions';
  createConnection: Scalars['Boolean']['output'];
  /** Permissions to create a dataset in the workspace */
  createDataset: Scalars['Boolean']['output'];
  /** User can create objects in the workspace's bucket. */
  createObject: Scalars['Boolean']['output'];
  createPipeline: Scalars['Boolean']['output'];
  createPipelineTemplateVersion: Scalars['Boolean']['output'];
  /** Permission to create a saved query in the workspace. */
  createSavedQuery: Scalars['Boolean']['output'];
  delete: Scalars['Boolean']['output'];
  deleteDatabaseTable: Scalars['Boolean']['output'];
  /** User can delete objects in the workspace's bucket. */
  deleteObject: Scalars['Boolean']['output'];
  /** User can download objects from the workspace's bucket. */
  downloadObject: Scalars['Boolean']['output'];
  duplicate: Scalars['Boolean']['output'];
  generateToken: Scalars['Boolean']['output'];
  launchNotebookServer: Scalars['Boolean']['output'];
  manageAi: Scalars['Boolean']['output'];
  manageMembers: Scalars['Boolean']['output'];
  managePublicFiles: Scalars['Boolean']['output'];
  manageTags: Scalars['Boolean']['output'];
  /** Permission to make one's own saved queries of the workspace public. */
  shareSavedQuery: Scalars['Boolean']['output'];
  update: Scalars['Boolean']['output'];
};

/** The files of the "public" folder at the root of a workspace filesystem, which anyone with their link can download. */
export type WorkspacePublicFiles = {
  __typename?: 'WorkspacePublicFiles';
  folderExists: Scalars['Boolean']['output'];
  url?: Maybe<Scalars['String']['output']>;
};

/** Represents a minimal workspace reference in the token payload. */
export type WorkspaceRef = {
  __typename?: 'WorkspaceRef';
  id: Scalars['UUID']['output'];
  slug: Scalars['String']['output'];
};

export enum WriteFileContentError {
  AlreadyExists = 'ALREADY_EXISTS',
  FileTooLarge = 'FILE_TOO_LARGE',
  InvalidPath = 'INVALID_PATH',
  NotFound = 'NOT_FOUND',
  PermissionDenied = 'PERMISSION_DENIED'
}

export type WriteFileContentInput = {
  content: Scalars['String']['input'];
  filePath: Scalars['String']['input'];
  overwrite?: InputMaybe<Scalars['Boolean']['input']>;
  workspaceSlug: Scalars['String']['input'];
};

export type WriteFileContentResult = {
  __typename?: 'WriteFileContentResult';
  errors: Array<WriteFileContentError>;
  filePath?: Maybe<Scalars['String']['output']>;
  size?: Maybe<Scalars['Int']['output']>;
  success: Scalars['Boolean']['output'];
};
