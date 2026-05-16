import { useMemo } from "react";
import { Canvas } from "@react-three/fiber";
import { Grid, OrbitControls } from "@react-three/drei";
import * as THREE from "three";

function fmt(value, digits = 2) {
  if (value === undefined || value === null || Number.isNaN(Number(value))) {
    return "--";
  }
  return Number(value).toFixed(digits);
}

function buildGeometry(dataset) {
  if (!dataset?.positions?.length) {
    return null;
  }

  const positions = dataset.positions;
  const colors = dataset.colors || [];
  const bounds = dataset.bounds;
  const center = [
    (bounds.min_xyz[0] + bounds.max_xyz[0]) / 2,
    (bounds.min_xyz[1] + bounds.max_xyz[1]) / 2,
    (bounds.min_xyz[2] + bounds.max_xyz[2]) / 2,
  ];

  const positionArray = new Float32Array(positions.length * 3);
  const colorArray = new Float32Array(positions.length * 3);
  positions.forEach((point, index) => {
    positionArray[index * 3] = point[0] - center[0];
    positionArray[index * 3 + 1] = point[2] - center[2];
    positionArray[index * 3 + 2] = -(point[1] - center[1]);

    const color = colors[index] || [0.62, 0.68, 0.74];
    colorArray[index * 3] = color[0];
    colorArray[index * 3 + 1] = color[1];
    colorArray[index * 3 + 2] = color[2];
  });

  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.BufferAttribute(positionArray, 3));
  geometry.setAttribute("color", new THREE.BufferAttribute(colorArray, 3));
  geometry.computeBoundingSphere();
  return geometry;
}

function PointCloud({ dataset, selected }) {
  const geometry = useMemo(() => buildGeometry(dataset), [dataset]);
  if (!geometry) {
    return null;
  }

  return (
    <points geometry={geometry}>
      <pointsMaterial
        size={selected ? 0.42 : 0.28}
        sizeAttenuation
        vertexColors
        opacity={selected ? 1 : 0.58}
        transparent={!selected}
      />
    </points>
  );
}

export function ViewerPanel({ pointCloud, segmentation, odmStatus }) {
  const metrics = segmentation?.metrics;
  const visibleDataset = segmentation || pointCloud;
  const pointCount = visibleDataset?.sampled_count || visibleDataset?.positions?.length || 0;

  return (
    <main className="viewer-shell">
      <header className="viewer-header">
        <div>
          <p className="eyebrow">Point Cloud Workspace</p>
          <h2>{segmentation ? "Segmented stockpile" : "Reconstruction preview"}</h2>
        </div>
        <div className="stats-row">
          <div className="stat-card">
            <span>Area</span>
            <strong>{fmt(metrics?.area_m2)} m2</strong>
          </div>
          <div className="stat-card">
            <span>Fill</span>
            <strong>{fmt(metrics?.fill_volume_m3)} m3</strong>
          </div>
          <div className="stat-card">
            <span>Net</span>
            <strong>{fmt(metrics?.net_volume_m3)} m3</strong>
          </div>
          <div className="stat-card">
            <span>Points</span>
            <strong>{pointCount.toLocaleString()}</strong>
          </div>
        </div>
      </header>

      <section className="scene-panel">
        <Canvas camera={{ position: [70, 55, 80], fov: 45 }} dpr={[1, 1.6]}>
          <color attach="background" args={["#111312"]} />
          <ambientLight intensity={0.8} />
          <directionalLight position={[30, 70, 40]} intensity={1.2} />
          <Grid
            args={[220, 44]}
            cellColor="#2b332f"
            sectionColor="#6f7e6d"
            fadeDistance={260}
            fadeStrength={1.1}
          />
          {pointCloud ? <PointCloud dataset={pointCloud} /> : null}
          {segmentation ? <PointCloud dataset={segmentation} selected /> : null}
          <OrbitControls makeDefault enableDamping dampingFactor={0.08} />
        </Canvas>
        {!visibleDataset ? (
          <div className="empty-state">
            <strong>{odmStatus?.status || "No project loaded"}</strong>
            <span>Load an ODM result, then open the point cloud preview.</span>
          </div>
        ) : null}
      </section>
    </main>
  );
}
