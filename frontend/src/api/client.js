import axios from "axios";

const api = axios.create({
  baseURL: "http://127.0.0.1:8000/api",
  timeout: 300000,
});

export async function fetchWorkspaceSummary() {
  const response = await api.get("/system/workspace");
  return response.data;
}

export async function fetchOdmProjects() {
  const response = await api.get("/odm/projects");
  return response.data;
}

export async function fetchOdmStatus(projectName) {
  const response = await api.get("/odm/status", {
    params: projectName ? { project_name: projectName } : {},
  });
  return response.data;
}

export async function runOdmTask(payload) {
  const response = await api.post("/odm/run", payload);
  return response.data;
}

export async function loadOdmResult(projectName) {
  const response = await api.post("/odm/load", { project_name: projectName });
  return response.data;
}

export async function fetchPointCloudPreview(projectName, maxPoints = 18000) {
  const response = await api.get("/analysis/pointcloud/preview", {
    params: { project_name: projectName, max_points: maxPoints },
  });
  return response.data;
}

export async function runSegmentation(payload) {
  const response = await api.post("/analysis/segmentation/run", payload);
  return response.data;
}
