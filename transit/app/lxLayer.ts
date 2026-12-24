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
  Scene,
  WebGLRenderer,
} from "three";
import { axess } from "../tools/axess/model.mjs";
import { roadPose, type Motion } from "./motion";

export type FleetPin = {
  marker: Marker;
  motion: Motion;
  frameTime: number;
  modelEligible: boolean;
};

// Share one compact prototype, one atlas and the map's existing WebGL context.
// Vehicle numbers stay on the accessible pins. A particular LX may not be 2742.
export function lxLayer(
  fleet: ReadonlyMap<string, FleetPin>,
  dark: boolean,
): CustomLayerInterface {
  const scene = new Scene(),
    camera = new Camera(),
    local = new Matrix4();
  const models = new Map<string, { model: Group; pin: HTMLElement }>();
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
    entry.pin.removeAttribute("data-lx-model");
    entry.pin.style.removeProperty("--lx-lift");
    scene.remove(entry.model);
    models.delete(id);
  }
  function dispose() {
    for (const id of models.keys()) remove(id);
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
    id: "lx-vehicles",
    type: "custom",
    renderingMode: "3d",
    onAdd(m, gl) {
      map = m;
      try {
        prototype = axess("", "LX", true);
        renderer = new WebGLRenderer({ canvas: m.getCanvas(), context: gl });
        renderer.autoClear = false;
      } catch {
        dispose();
      }
    },
    onRemove: dispose,
    render(gl, options) {
      if (!renderer || !prototype || gl.isContextLost()) return;
      try {
        const zoom = map.getZoom();
        for (const [id, entry] of models) {
          const target = fleet.get(id);
          if (
            zoom < 16.5 ||
            !target?.modelEligible ||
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
            entry = { model: prototype.clone(), pin: marker.getElement() };
            models.set(id, entry);
            scene.add(entry.model);
            entry.pin.dataset.lxModel = "";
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
          if (pin.style.getPropertyValue("--lx-lift") !== lift + "px")
            pin.style.setProperty("--lx-lift", lift + "px");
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
