import { useEffect, useState } from "react";
import {
  fetchOdmProjects,
  fetchOdmStatus,
  fetchPointCloudPreview,
  fetchWorkspaceSummary,
  loadOdmResult,
  runOdmTask,
  runSegmentation,
} from "./api/client";
import { Sidebar } from "./components/Sidebar";
import { ViewerPanel } from "./components/ViewerPanel";
import "./styles/app.css";

const defaultSummary = {
  project_root: "loading...",
  images_dir: "loading...",
  labels_dir: "loading...",
  artifacts_dir: "loading...",
  odm_projects_dir: "loading...",
  frontend_dir: "loading...",
};

export default function App() {
  const [workspaceSummary, setWorkspaceSummary] = useState(defaultSummary);
  const [projects, setProjects] = useState([]);
  const [projectName, setProjectName] = useState("stockpile_demo");
  const [odmStatus, setOdmStatus] = useState(null);
  const [pointCloud, setPointCloud] = useState(null);
  const [segmentation, setSegmentation] = useState(null);
  const [segmentationMode, setSegmentationMode] = useState("manual");
  const [gridSize, setGridSize] = useState("");
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    fetchWorkspaceSummary()
      .then(setWorkspaceSummary)
      .catch((err) => {
        setError(err.message);
      });
  }, []);

  useEffect(() => {
    refreshProjects();
  }, []);

  useEffect(() => {
    if (!projectName) {
      return undefined;
    }

    let cancelled = false;
    async function refreshStatus() {
      try {
        const status = await fetchOdmStatus(projectName);
        if (!cancelled) {
          setOdmStatus(status);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message);
        }
      }
    }

    refreshStatus();
    const timer = window.setInterval(refreshStatus, 3000);
    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, [projectName]);

  async function refreshProjects() {
    const result = await fetchOdmProjects();
    setProjects(result);
    if (result.length > 0 && !result.some((item) => item.project_name === projectName)) {
      setProjectName(result[0].project_name);
    }
  }

  async function handleRunOdm() {
    setBusy("odm");
    setError("");
    try {
      const result = await runOdmTask({ project_name: projectName });
      setOdmStatus(result);
      await refreshProjects();
    } catch (err) {
      setError(err.response?.data?.detail || err.message);
    } finally {
      setBusy("");
    }
  }

  async function handleLoadOdm() {
    setBusy("load");
    setError("");
    try {
      const result = await loadOdmResult(projectName);
      setOdmStatus(result);
      await refreshProjects();
    } catch (err) {
      setError(err.response?.data?.detail || err.message);
    } finally {
      setBusy("");
    }
  }

  async function handleLoadPointCloud() {
    setBusy("pointcloud");
    setError("");
    try {
      const result = await fetchPointCloudPreview(projectName);
      setPointCloud(result);
      setSegmentation(null);
    } catch (err) {
      setError(err.response?.data?.detail || err.message);
    } finally {
      setBusy("");
    }
  }

  async function handleRunSegmentation() {
    setBusy("segmentation");
    setError("");
    try {
      const result = await runSegmentation({
        project_name: projectName,
        mode: segmentationMode,
        grid_size: gridSize === "" ? null : Number(gridSize),
      });
      setSegmentation(result);
    } catch (err) {
      setError(err.response?.data?.detail || err.message);
    } finally {
      setBusy("");
    }
  }

  return (
    <div className="app-shell">
      <Sidebar
        workspaceSummary={workspaceSummary}
        projects={projects}
        projectName={projectName}
        setProjectName={setProjectName}
        odmStatus={odmStatus}
        segmentationMode={segmentationMode}
        setSegmentationMode={setSegmentationMode}
        gridSize={gridSize}
        setGridSize={setGridSize}
        busy={busy}
        error={error}
        onRunOdm={handleRunOdm}
        onLoadOdm={handleLoadOdm}
        onLoadPointCloud={handleLoadPointCloud}
        onRunSegmentation={handleRunSegmentation}
      />
      <ViewerPanel pointCloud={pointCloud} segmentation={segmentation} odmStatus={odmStatus} />
    </div>
  );
}
