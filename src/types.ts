export enum BlockEnum {
  // IO
  DataReader = 'data-reader',
  JsonViewer = 'json-viewer',
  DataViz = 'data-viz',
  SchemaExtractor = 'schema-extractor',
  DataTransform = 'data-transform',
  SubFlow = 'sub-flow',
  CompileExport = 'compile-export',
  // Pandas
  PandasReadCSV = 'pandas-read-csv',
  PandasReadJSON = 'pandas-read-json',
  PandasReadParquet = 'pandas-read-parquet',
  PandasReadExcel = 'pandas-read-excel',
  PandasSelectColumns = 'pandas-select-columns',
  PandasRenameColumns = 'pandas-rename-columns',
  PandasDropColumns = 'pandas-drop-columns',
  PandasFilterRows = 'pandas-filter-rows',
  PandasQuery = 'pandas-query',
  PandasAssign = 'pandas-assign',
  PandasAstype = 'pandas-astype',
  PandasFillna = 'pandas-fillna',
  PandasDropna = 'pandas-dropna',
  PandasDropDuplicates = 'pandas-drop-duplicates',
  PandasSortValues = 'pandas-sort-values',
  PandasMerge = 'pandas-merge',
  PandasConcat = 'pandas-concat',
  PandasGroupbyAgg = 'pandas-groupby-agg',
  PandasPivotTable = 'pandas-pivot-table',
  PandasMelt = 'pandas-melt',
  PandasExplode = 'pandas-explode',
  PandasHead = 'pandas-head',
  PandasSample = 'pandas-sample',
  PandasDescribe = 'pandas-describe',
  PandasValueCounts = 'pandas-value-counts',
  PandasToCSV = 'pandas-to-csv',
  PandasToJSON = 'pandas-to-json',
  PandasToParquet = 'pandas-to-parquet',
  PandasToExcel = 'pandas-to-excel',
  // NumPy
  NPArray = 'np-array',
  NPReshape = 'np-reshape',
  NPStats = 'np-stats',
  NPArithmetic = 'np-arithmetic',
  NPConcat = 'np-concat',
  // Streamlit
  StreamlitFileUploader = 'streamlit-file-uploader',
  StreamlitTextInput = 'streamlit-text-input',
  StreamlitTextArea = 'streamlit-text-area',
  StreamlitNumberInput = 'streamlit-number-input',
  StreamlitSelectbox = 'streamlit-selectbox',
  StreamlitMultiselect = 'streamlit-multiselect',
  StreamlitSlider = 'streamlit-slider',
  StreamlitCheckbox = 'streamlit-checkbox',
  StreamlitButton = 'streamlit-button',
  StreamlitWrite = 'streamlit-write',
  StreamlitMarkdown = 'streamlit-markdown',
  StreamlitCode = 'streamlit-code',
  StreamlitJson = 'streamlit-json',
  StreamlitDataframe = 'streamlit-dataframe',
  StreamlitDataEditor = 'streamlit-data-editor',
  StreamlitTable = 'streamlit-table',
  StreamlitMetric = 'streamlit-metric',
  StreamlitLineChart = 'streamlit-line-chart',
  StreamlitBarChart = 'streamlit-bar-chart',
  StreamlitAreaChart = 'streamlit-area-chart',
  StreamlitScatterChart = 'streamlit-scatter-chart',
  StreamlitMap = 'streamlit-map',
  StreamlitImage = 'streamlit-image',
  StreamlitAudio = 'streamlit-audio',
  StreamlitVideo = 'streamlit-video',
  StreamlitDownloadButton = 'streamlit-download-button',
  StreamlitColumns = 'streamlit-columns',
  StreamlitTabs = 'streamlit-tabs',
  StreamlitExpander = 'streamlit-expander',
  // OpenAI
  OpenAIChatCompletion = 'openai-chat-completion',
  OpenAIResponsesCreate = 'openai-responses-create',
  OpenAITextGeneration = 'openai-text-generation',
  OpenAIEmbedding = 'openai-embedding',
  OpenAIBatchEmbedding = 'openai-batch-embedding',
  OpenAIImageGeneration = 'openai-image-generation',
  OpenAIImageEdit = 'openai-image-edit',
  OpenAIAudioTranscription = 'openai-audio-transcription',
  OpenAIAudioTranslation = 'openai-audio-translation',
  OpenAITextToSpeech = 'openai-text-to-speech',
  OpenAIStructuredOutput = 'openai-structured-output',
  OpenAIJsonSchemaParse = 'openai-json-schema-parse',
  OpenAIClassifyText = 'openai-classify-text',
  OpenAIExtractFields = 'openai-extract-fields',
  OpenAISummarizeText = 'openai-summarize-text',
  OpenAIRewriteText = 'openai-rewrite-text',
  OpenAITranslateText = 'openai-translate-text',
  OpenAIRerankLikeScore = 'openai-rerank-like-score',
  OpenAIPromptTemplate = 'openai-prompt-template',
  // Polars
  PolarsReadCSV = 'polars-read-csv',
  PolarsReadJSON = 'polars-read-json',
  PolarsReadParquet = 'polars-read-parquet',
  PolarsReadExcel = 'polars-read-excel',
  PolarsScanCSV = 'polars-scan-csv',
  PolarsScanParquet = 'polars-scan-parquet',
  PolarsScanNdjson = 'polars-scan-ndjson',
  PolarsSelectColumns = 'polars-select-columns',
  PolarsRenameColumns = 'polars-rename-columns',
  PolarsDropColumns = 'polars-drop-columns',
  PolarsFilterRows = 'polars-filter-rows',
  PolarsWithColumns = 'polars-with-columns',
  PolarsCast = 'polars-cast',
  PolarsFillNull = 'polars-fill-null',
  PolarsDropNulls = 'polars-drop-nulls',
  PolarsUnique = 'polars-unique',
  PolarsSort = 'polars-sort',
  PolarsJoin = 'polars-join',
  PolarsConcat = 'polars-concat',
  PolarsGroupByAgg = 'polars-group-by-agg',
  PolarsPivot = 'polars-pivot',
  PolarsMelt = 'polars-melt',
  PolarsExplode = 'polars-explode',
  PolarsCollect = 'polars-collect',
  PolarsHead = 'polars-head',
  PolarsSample = 'polars-sample',
  PolarsDescribe = 'polars-describe',
  PolarsToPandas = 'polars-to-pandas',
  PolarsToArrow = 'polars-to-arrow',
  PolarsToCSV = 'polars-to-csv',
  PolarsToParquet = 'polars-to-parquet',
  // Datasets
  DatasetsLoadDataset = 'datasets-load-dataset',
  DatasetsLoadFromDisk = 'datasets-load-from-disk',
  DatasetsSaveToDisk = 'datasets-save-to-disk',
  DatasetsFromPandas = 'datasets-from-pandas',
  DatasetsToPandas = 'datasets-to-pandas',
  DatasetsFromDict = 'datasets-from-dict',
  DatasetsFromJSON = 'datasets-from-json',
  DatasetsFromCSV = 'datasets-from-csv',
  DatasetsFromParquet = 'datasets-from-parquet',
  DatasetsMap = 'datasets-map',
  DatasetsBatchMap = 'datasets-batch-map',
  DatasetsFilter = 'datasets-filter',
  DatasetsSelect = 'datasets-select',
  DatasetsShuffle = 'datasets-shuffle',
  DatasetsSort = 'datasets-sort',
  DatasetsTrainTestSplit = 'datasets-train-test-split',
  DatasetsShard = 'datasets-shard',
  DatasetsRenameColumn = 'datasets-rename-column',
  DatasetsRenameColumns = 'datasets-rename-columns',
  DatasetsRemoveColumns = 'datasets-remove-columns',
  DatasetsCast = 'datasets-cast',
  DatasetsCastColumn = 'datasets-cast-column',
  DatasetsFlatten = 'datasets-flatten',
  DatasetsConcatenateDatasets = 'datasets-concatenate-datasets',
  DatasetsInterleaveDatasets = 'datasets-interleave-datasets',
  DatasetsWithFormat = 'datasets-with-format',
  DatasetsSetFormat = 'datasets-set-format',
  DatasetsResetFormat = 'datasets-reset-format',
  DatasetsAddColumn = 'datasets-add-column',
  DatasetsAddItem = 'datasets-add-item',
  DatasetsPushToHub = 'datasets-push-to-hub',
  // Pipeline
  PipelineNode = 'pipeline-node',
}

export enum NodeCategory {
  IO = 'io',
  Pandas = 'pandas',
  NumPy = 'numpy',
  Streamlit = 'streamlit',
  OpenAI = 'openai',
  Polars = 'polars',
  Datasets = 'datasets',
  Pipeline = 'pipeline',
}

export enum NodeStatus {
  Idle = 'idle',
  Running = 'running',
  Succeeded = 'succeeded',
  Failed = 'failed',
}

export type NodeProps = {
  id: string
  data: CommonNodeType
}

export type CommonNodeType<T = {}> = {
  _connectedSourceHandleIds?: string[]
  _connectedTargetHandleIds?: string[]
  selected?: boolean
  title: string
  desc: string
  type: BlockEnum
  width?: number
  height?: number
  _status?: NodeStatus
  _result?: any
  paramValues?: Record<string, any>
  subNodes?: Node[]
  subEdges?: Edge[]
} & T

export type Node = {
  id: string
  type: string
  position: { x: number; y: number }
  data: CommonNodeType
}

export type Edge = {
  id: string
  source: string
  target: string
  sourceHandle?: string | null
  targetHandle?: string | null
  type?: string
  data?: Record<string, any>
}

export type WorkflowDataUpdater = {
  nodes: Node[]
  edges: Edge[]
  viewport: { x: number; y: number; zoom: number }
}

// ── Sub-flow Types ────────────────────────────────────────────────────

export type SubFlowBreadcrumb = {
  nodeId: string
  title: string
}

export type SubFlowState = {
  /** Stack of sub-flow breadcrumbs for nested navigation */
  subFlowStack: SubFlowBreadcrumb[]
  /** Whether we're currently viewing a sub-flow's internal graph */
  insideSubFlow: boolean
}

// ── I/O Schema Types ──────────────────────────────────────────────────

export type PortSchema = {
  name: string
  data_type: string
  required_fields: string[]
  description: string
}

export type ParamSchema = {
  name: string
  type: string
  default: any
  options: string[]
  description: string
}

export type NodeIOSchema = {
  node_type: string
  category: string
  sub_category: string
  label: string
  inputs: PortSchema[]
  outputs: PortSchema[]
  params: ParamSchema[]
}