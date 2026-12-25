import {
  MercatorCoordinate,
  type Marker,
  type CustomLayerInterface,
  type Map as GLMap,
} from "maplibre-gl";
import {
  Camera,
  DirectionalLight,
  Group,
  HemisphereLight,
  Matrix4,
  Mesh,
  type MeshStandardMaterial,
  Scene,
  WebGLRenderer,
} from "three";
import { axess, fleetPaint } from "../tools/axess/model.mjs";
import { roadPose, type Motion } from "./motion";

export type FleetPin = {
  marker: Marker;
  motion: Motion;
  frameTime: number;
  modelEligible: boolean;
};

// All routes share one compact geometry and the map's existing WebGL context.
// Fleet IDs stay on the pins, as the vehicle body is illustrative.
export function busLayer(
  fleet: ReadonlyMap<string, FleetPin>,
  dark: boolean,
): CustomLayerInterface {
  const scene = new Scene(),
    camera = new Camera(),
    local = new Matrix4();
  const models = new Map<
    string,
    { model: Group; pin: HTMLElement; route: string }
  >();
  const paints = new Map<string, MeshStandardMaterial>();
  function createModel(route: string) {
    if (!prototype) {
      prototype = axess("", route, true);
    }
    const model = prototype.clone();
    // Only the painted shell differs between routes. Wheel and trim materials
    // and all geometry remain shared, including when a bus changes assignment.
    if (route !== prototype.userData.display) {
      let paint = paints.get(route);
      if (!paint) {
        paint = fleetPaint("", route, true);
        paints.set(route, paint);
      }
      const shell = model.getObjectByName("Coachwork") as Mesh;
      shell.material = paint;
      model.userData.display = route;
    }
    return model;
  }
  function releasePaint(route: string) {
    const paint = paints.get(route);
    paint?.map?.dispose();
    paint?.dispose();
    paints.delete(route);
  }
  const sun = new DirectionalLight(0xfff9eb, dark ? 1.3 : 2);
  sun.position.set(-8, 14, -6);
  scene.add(
    new HemisphereLight(
      dark ? 0xd5e0ff : 0xffffff,
      0xc4ccd4,
      dark ? 1.45 : 2.15,
    ),
    sun,
  );
  let prototype: Group | undefined, renderer: WebGLRenderer | undefined;
  function remove(id: string) {
    const entry = models.get(id);
    if (!entry) return;
    entry.pin.removeAttribute("data-bus-model");
    entry.pin.style.removeProperty("--bus-lift");
    scene.remove(entry.model);
    models.delete(id);
    if (
      paints.has(entry.route) &&
      !Array.from(models.values()).some((m) => m.route === entry.route)
    )
      releasePaint(entry.route);
  }
  function dispose() {
    for (const id of models.keys()) remove(id);
    for (const route of paints.keys()) releasePaint(route);
    prototype?.traverse((m) => {
      if (m instanceof Mesh) {
        m.geometry.dispose();
        m.material.map?.dispose();
        m.material.dispose();
      }
    });
    prototype = undefined;
    renderer?.dispose();
    renderer = undefined;
  }
  let map: GLMap;
  return {
    id: "bus-vehicles",
    type: "custom",
    renderingMode: "3d",
    onAdd(m, gl) {
      map = m;
      try {
        renderer = new WebGLRenderer({ canvas: m.getCanvas(), context: gl });
        renderer.autoClear = false;
      } catch {
        dispose();
      }
    },
    onRemove: dispose,
    render(gl, options) {
      if (!renderer || gl.isContextLost()) return;
      try {
        const zoom = map.getZoom();
        for (const [id, entry] of models) {
          const target = fleet.get(id);
          if (
            zoom < 16.5 ||
            !target?.modelEligible ||
            target.motion.report.route !== entry.route ||
            target.marker.getElement() !== entry.pin
          )
            remove(id);
        }
        if (zoom < 16.5) return;
        // Multiply at double precision around a nearby origin before uploading
        // to the GPU. Model +X east, +Y up, +Z south. Mercator +Z is up.
        const origin = MercatorCoordinate.fromLngLat(map.getCenter());
        const unit = origin.meterInMercatorCoordinateUnits();
        local.set(
          unit,
          0,
          0,
          origin.x,
          0,
          0,
          unit,
          origin.y,
          0,
          unit,
          0,
          0,
          0,
          0,
          0,
          1,
        );
        camera.projectionMatrix
          .fromArray(options.defaultProjectionData.mainMatrix)
          .multiply(local);
        camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
        const canvas = map.getCanvas();
        for (const [
          id,
          { marker, motion, frameTime, modelEligible },
        ] of fleet) {
          if (!modelEligible) continue;
          const ll = marker.getLngLat(),
            p = map.project(ll);
          const pose = roadPose(motion, frameTime);
          if (
            !pose ||
            p.x < -120 ||
            p.y < -120 ||
            p.x > canvas.clientWidth + 120 ||
            p.y > canvas.clientHeight + 120
          ) {
            remove(id);
            continue;
          }
          let entry = models.get(id);
          if (!entry) {
            const route = motion.report.route;
            entry = {
              model: createModel(route),
              pin: marker.getElement(),
              route,
            };
            models.set(id, entry);
            scene.add(entry.model);
            entry.pin.dataset.busModel = entry.model.userData.display;
          }
          const { model, pin } = entry;
          const at = MercatorCoordinate.fromLngLat(ll);
          const scale = at.meterInMercatorCoordinateUnits() / unit;
          model.position.set(
            (at.x - origin.x) / unit,
            0,
            (at.y - origin.y) / unit,
          );
          model.scale.setScalar(scale);
          model.rotation.y = -pose.bearing;
          for (const wheel of model.children) {
            if (wheel.name.startsWith("Front") || wheel.name.startsWith("Rear"))
              wheel.rotation.x = -pose.meters / 0.502;
          }
          const lift = -Math.ceil(6.8 * unit * scale * 512 * 2 ** zoom);
          if (pin.style.getPropertyValue("--bus-lift") !== lift + "px")
            pin.style.setProperty("--bus-lift", lift + "px");
        }
        if (!models.size) return;
        renderer.resetState();
        renderer.render(scene, camera);
      } catch {
        dispose();
      }
    },
  };
}
