import { Suspense, useEffect, useMemo, useState } from "react";
import { Canvas } from "@react-three/fiber";
import { Line, OrbitControls, useGLTF } from "@react-three/drei";
import * as THREE from "three";
import { artifactUrl, type Scene3D as SceneData, type Scene3DObject } from "../lib/api";
import { cssVar } from "../lib/route";

// Guard against invisible geometry: a near-black color on the dark background is
// unreadable, so fall back to a bright accent when the requested color is too dark.
function safeColor(input: string | undefined, fallback: string): THREE.Color {
  const c = new THREE.Color(input ?? fallback);
  const luminance = 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b;
  return luminance < 0.2 ? new THREE.Color(fallback) : c;
}

// Center + scale every object so any scene (a unit cube or a Lorenz attractor)
// fits the same view. Returns the transform for consistent framing.
function useBounds(objects: Scene3DObject[]) {
  return useMemo(() => {
    const box = new THREE.Box3();
    const v = new THREE.Vector3();
    for (const obj of objects) {
      for (const p of obj.points ?? []) box.expandByPoint(v.set(p[0], p[1], p[2]));
      if (obj.kind === "solid" && obj.bounds) {
        box.expandByPoint(v.set(...obj.bounds.min));
        box.expandByPoint(v.set(...obj.bounds.max));
      }
    }
    const center = box.getCenter(new THREE.Vector3());
    const size = box.getSize(new THREE.Vector3());
    const scale = Math.max(size.x, size.y, size.z) / 2 || 1;
    return { center, scale };
  }, [objects]);
}

function PointsObject({
  obj,
  center,
  scale,
}: {
  obj: Scene3DObject;
  center: THREE.Vector3;
  scale: number;
}) {
  const object = useMemo(() => {
    const n = obj.points.length;
    const positions = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) {
      positions[i * 3] = (obj.points[i][0] - center.x) / scale;
      positions[i * 3 + 1] = (obj.points[i][1] - center.y) / scale;
      positions[i * 3 + 2] = (obj.points[i][2] - center.z) / scale;
    }
    const geom = new THREE.BufferGeometry();
    geom.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));

    const hasColors = Array.isArray(obj.colors) && obj.colors.length === n;
    if (hasColors) {
      const colors = new Float32Array(n * 3);
      // Scene colors are sRGB values; three.js expects linear vertex colors, so convert.
      const c = new THREE.Color();
      for (let i = 0; i < n; i++) {
        c.setRGB(obj.colors![i][0], obj.colors![i][1], obj.colors![i][2], THREE.SRGBColorSpace);
        colors[i * 3] = c.r;
        colors[i * 3 + 1] = c.g;
        colors[i * 3 + 2] = c.b;
      }
      geom.setAttribute("color", new THREE.Float32BufferAttribute(colors, 3));
    }

    const material = new THREE.PointsMaterial({
      size: (obj.size ?? 0.02) * 2,
      sizeAttenuation: true,
      vertexColors: hasColors,
      color: hasColors ? new THREE.Color(0xffffff) : safeColor(obj.color, cssVar("--accent")),
    });
    return new THREE.Points(geom, material);
  }, [obj, center, scale]);

  return <primitive object={object} />;
}

function LineObject({
  obj,
  center,
  scale,
}: {
  obj: Scene3DObject;
  center: THREE.Vector3;
  scale: number;
}) {
  const pts = useMemo(
    () =>
      obj.points.map(
        (p) =>
          [(p[0] - center.x) / scale, (p[1] - center.y) / scale, (p[2] - center.z) / scale] as [
            number,
            number,
            number,
          ],
      ),
    [obj, center, scale],
  );
  return <Line points={pts} color={safeColor(obj.color, cssVar("--accent"))} lineWidth={1.5} />;
}

// A solid is meshed by v3d in scene units with Z up. The GLB's root node converts to
// glTF's Y-up metres, so read the raw vertices and skip that node: the axes then match
// the points (x, y, z map straight to three.js x, y, z).
function SolidObject({
  obj,
  center,
  scale,
}: {
  obj: Scene3DObject;
  center: THREE.Vector3;
  scale: number;
}) {
  const gltf = useGLTF(artifactUrl(obj.glb as string));
  const group = useMemo(() => {
    const color = new THREE.Color(obj.color ?? "#9ca3af");
    const off = obj.offset ?? [0, 0, 0];
    const g = new THREE.Group();
    g.scale.setScalar(1 / scale);
    g.position.set(
      (off[0] - center.x) / scale,
      (off[1] - center.y) / scale,
      (off[2] - center.z) / scale,
    );
    gltf.scene.traverse((node) => {
      if (!(node instanceof THREE.Mesh)) return;
      const geom = node.geometry.clone();
      geom.computeVertexNormals();
      const material = new THREE.MeshStandardMaterial({
        color,
        metalness: 0,
        roughness: 0.6,
        transparent: true,
        opacity: obj.opacity ?? 0.25,
        depthWrite: false,
        side: THREE.DoubleSide,
      });
      const mesh = new THREE.Mesh(geom, material);
      mesh.renderOrder = 1; // after the points, so they show through
      g.add(mesh);
    });
    return g;
  }, [gltf, obj, center, scale]);
  // The group's scale applies to the raw vertices; the offset above is already scaled.
  return <primitive object={group} />;
}

function SolidLegend({ scene }: { scene: SceneData }) {
  const solids = scene.objects.filter((o) => o.kind === "solid");
  if (!solids.length && !scene.notes?.length) return null;
  const fmt = (n?: number | null) => (n == null ? "?" : Number(n.toPrecision(3)).toString());
  return (
    <ul className="scene3d-legend">
      {solids.map((o, i) => (
        <li key={i} className={o.error ? "is-error" : undefined}>
          <span className="swatch" style={{ background: o.color ?? "#9ca3af" }} />
          <strong>{o.label || `solid ${i + 1}`}</strong>
          {o.error ? (
            <span> {o.error}</span>
          ) : (
            <span>
              {" "}
              volume {fmt(o.stats?.volume)}, {o.stats?.triangles ?? "?"} triangles
              {o.stats?.watertight ? ", watertight" : ""}
            </span>
          )}
        </li>
      ))}
      {scene.notes?.map((n, i) => (
        <li key={`n${i}`}>{n}</li>
      ))}
    </ul>
  );
}

function SceneContent({ scene }: { scene: SceneData }) {
  const { center, scale } = useBounds(scene.objects);
  return (
    <>
      <ambientLight intensity={0.7} />
      <pointLight position={[5, 5, 5]} intensity={0.6} />
      <gridHelper args={[6, 12, cssVar("--lab-grid-major"), cssVar("--lab-grid-minor")]} position={[0, -1.2, 0]} />
      {scene.objects.map((obj, i) =>
        obj.kind === "solid" ? null : obj.kind === "line" ? (
          <LineObject key={i} obj={obj} center={center} scale={scale} />
        ) : (
          <PointsObject key={i} obj={obj} center={center} scale={scale} />
        ),
      )}
      {scene.objects.map((obj, i) =>
        obj.kind === "solid" && obj.glb && !obj.error ? (
          <Suspense key={`s${i}`} fallback={null}>
            <SolidObject obj={obj} center={center} scale={scale} />
          </Suspense>
        ) : null,
      )}
      <OrbitControls enablePan enableZoom enableRotate makeDefault />
    </>
  );
}

export default function Scene3D({ url }: { url: string }) {
  const [scene, setScene] = useState<SceneData | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    fetch(url)
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then((data) => active && setScene(data))
      .catch((e) => active && setError(String(e)));
    return () => {
      active = false;
    };
  }, [url]);

  if (error)
    return (
      <div className="scene3d scene3d-note">
        <p className="lab-empty-title">3D scene unavailable</p>
        <p>{error}</p>
      </div>
    );
  if (!scene)
    return (
      <div className="scene3d scene3d-note" aria-busy="true">
        <p className="lab-empty-title">Loading scene</p>
      </div>
    );

  return (
    <div className="scene3d">
      {/* "demand" renders only when the camera moves, so an idle scene costs nothing. */}
      <div className="scene3d-canvas">
        <Canvas frameloop="demand" camera={{ position: [2.1, 1.5, 2.1], fov: 50 }} dpr={[1, 2]}>
          <color attach="background" args={[cssVar("--lab-bg")]} />
          <SceneContent scene={scene} />
        </Canvas>
      </div>
      {scene.title && <div className="hud hud-top">{scene.title}</div>}
      <SolidLegend scene={scene} />
      <div className="hud hud-bottom">drag to rotate / scroll to zoom</div>
    </div>
  );
}
