import {
  Box,
  Calculator,
  CloudCog,
  Database,
  FolderOpen,
  MousePointer2,
  RefreshCw,
} from "lucide-react";

function StatusPill({ status }) {
  const value = status || "idle";
  return <span className={`status-pill status-${value}`}>{value}</span>;
}

export function Sidebar({
  workspaceSummary,
  projects,
  projectName,
  setProjectName,
  odmStatus,
  segmentationMode,
  setSegmentationMode,
  gridSize,
  setGridSize,
  busy,
  error,
  onRunOdm,
  onLoadOdm,
  onLoadPointCloud,
  onRunSegmentation,
}) {
  const isBusy = Boolean(busy);

  return (
    <aside className="sidebar">
      <section className="brand-panel">
        <div>
          <p className="eyebrow">PDJI</p>
          <h1>Drone Volume Workspace</h1>
        </div>
        <StatusPill status={odmStatus?.status} />
      </section>

      <section className="panel">
        <h2>Project</h2>
        <div className="action-stack">
          <label className="input-label" htmlFor="project-name">
            ODM project
          </label>
          <input
            id="project-name"
            className="text-input"
            list="project-list"
            value={projectName}
            onChange={(event) => setProjectName(event.target.value)}
          />
          <datalist id="project-list">
            {projects.map((project) => (
              <option key={project.project_name} value={project.project_name} />
            ))}
          </datalist>
        </div>

        <div className="button-grid">
          <button className="tool-button" onClick={onRunOdm} disabled={isBusy} title="Run ODM">
            <CloudCog size={17} />
            Run ODM
          </button>
          <button className="tool-button" onClick={onLoadOdm} disabled={isBusy} title="Load existing ODM result">
            <FolderOpen size={17} />
            Load
          </button>
        </div>

        {odmStatus ? (
          <dl className="compact-list">
            <div>
              <dt>Status</dt>
              <dd>{odmStatus.status}</dd>
            </div>
            <div>
              <dt>Images</dt>
              <dd>{odmStatus.image_count}</dd>
            </div>
            <div>
              <dt>Point clouds</dt>
              <dd>{odmStatus.outputs?.point_clouds?.length ?? 0}</dd>
            </div>
          </dl>
        ) : null}
      </section>

      <section className="panel">
        <h2>Segmentation</h2>
        <div className="segmented-control" role="group" aria-label="Segmentation mode">
          <button
            className={segmentationMode === "manual" ? "active" : ""}
            onClick={() => setSegmentationMode("manual")}
            type="button"
          >
            <MousePointer2 size={16} />
            Manual labels
          </button>
          <button
            className={segmentationMode === "automatic" ? "active" : ""}
            onClick={() => setSegmentationMode("automatic")}
            type="button"
          >
            <RefreshCw size={16} />
            Auto
          </button>
        </div>

        <div className="action-stack">
          <label className="input-label" htmlFor="grid-size">
            Grid size m
          </label>
          <input
            id="grid-size"
            className="text-input"
            inputMode="decimal"
            placeholder="auto"
            value={gridSize}
            onChange={(event) => setGridSize(event.target.value)}
          />
        </div>

        <div className="button-grid">
          <button className="tool-button" onClick={onLoadPointCloud} disabled={isBusy} title="Load point cloud">
            <Database size={17} />
            Point cloud
          </button>
          <button className="tool-button primary" onClick={onRunSegmentation} disabled={isBusy} title="Calculate volume">
            <Calculator size={17} />
            Calculate
          </button>
        </div>
      </section>

      <section className="panel">
        <h2>Workspace</h2>
        <dl className="meta-list">
          <div>
            <dt>Images</dt>
            <dd>{workspaceSummary.images_dir}</dd>
          </div>
          <div>
            <dt>Labels</dt>
            <dd>{workspaceSummary.labels_dir}</dd>
          </div>
          <div>
            <dt>ODM</dt>
            <dd>{workspaceSummary.odm_projects_dir}</dd>
          </div>
        </dl>
      </section>

      {busy ? (
        <section className="panel notice-panel">
          <Box size={16} />
          <span>Working on {busy}...</span>
        </section>
      ) : null}

      {error ? (
        <section className="panel warning-panel">
          <strong>Attention</strong>
          <p>{error}</p>
        </section>
      ) : null}
    </aside>
  );
}
