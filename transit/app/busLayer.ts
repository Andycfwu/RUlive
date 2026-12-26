import {
  MercatorCoordinate,
  type Marker,
  type CustomLayerInterface,
  type Map as GLMap,
} from "maplibre-gl";
import {
  Camera,
  CanvasTexture,
  DirectionalLight,
  Group,
  HemisphereLight,
  Matrix4,
  Mesh,
  MeshBasicMaterial,
  PlaneGeometry,
  type MeshStandardMaterial,
  Scene,
  WebGLRenderer,
} from "three";
import type { Variant } from "./fleet";
import { coach, fleetPaint } from "../tools/axess/model.mjs";
import { roadPose, type Motion } from "./motion";
import { landmarkLayer } from "./landmarkLayer";
import { groundWeight, roadSupport } from "./terrain";
import { terrainLayer } from "./terrainLayer";
import { entryZoom } from "./landmarks";

export type FleetPin = {
  marker: Marker;
  motion: Motion;
  frameTime: number;
  modelEligible: boolean;
  variant: Variant;
  number: string;
  selected: boolean;
  paintKey: string;
};

// A soft contact patch seats the wheels on the road without a shadow pass.
function footprint() {
  const canvas = document.createElement("canvas");
  canvas.width = 96;
  canvas.height = 320;
  const ctx = canvas.getContext("2d")!;
  for (let i = 1; i < 15; i++) {
    ctx.fillStyle = "rgba(16,22,30,0.037)";
    ctx.beginPath();
    ctx.roundRect(i, i, canvas.width - 2 * i, canvas.height - 2 * i, 12);
    ctx.fill();
  }
  const mesh = new Mesh(
    new PlaneGeometry(1, 1),
    new MeshBasicMaterial({
      map: new CanvasTexture(canvas),
      transparent: true,
      depthWrite: false,
    }),
  );
  mesh.rotation.x = -Math.PI / 2;
  mesh.position.set(0.06, 0.018, 0.075);
  return mesh;
}

// Within one map context, share running gear and body geometry. The paint
// holds both sign and number and is released when its last bus disappears.
export function busLayer(fleet: ReadonlyMap<string, FleetPin>, dark: boolean) {
  const scene = new Scene(),
    camera = new Camera(),
    local = new Matrix4();
  const models = new Map<
    string,
    { model: Group; pin: HTMLElement; key: string }
  >();
  const templates = new Map<Variant, Group>();
  const paints = new Map<string, MeshStandardMaterial>();
  let shadow: ReturnType<typeof footprint> | undefined;
  function createModel({
    paintKey,
    variant,
    number,
    selected,
    motion,
  }: FleetPin) {
    const geometry: Variant =
      variant === "xd40-panel" || variant === "xd40-stripes"
        ? "xd40"
        : variant === "shuttle-blue"
          ? "shuttle"
          : variant === "axess-23" || variant === "generic"
            ? "axess"
            : variant;
    let template = templates.get(geometry);
    if (!template) {
      template = coach(geometry);
      templates.set(geometry, template);
    }
    const model = template.clone();
    const route = motion.report.route;
    let paint = paints.get(paintKey);
    if (!paint) {
      paint = fleetPaint(number, route, true, variant, selected ? 1024 : 512);
      paints.set(paintKey, paint);
    }
    (model.getObjectByName("Coachwork") as Mesh).material = paint;
    Object.assign(model.userData, {
      variant,
      display: route,
      reference: number,
    });
    shadow ??= footprint();
    const contact = shadow.clone();
    contact.scale.set(3.5, model.userData.length + 1.13, 1);
    contact.name = "road-contact";
    model.add(contact);
    model.userData.frontAxle = -model.getObjectByName("FrontRight")!.position.z;
    model.userData.rearAxle = model.getObjectByName("RearRight")!.position.z;
    return model;
  }
  function releasePaint(key: string) {
    const paint = paints.get(key);
    paint?.map?.dispose();
    paint?.dispose();
    paints.delete(key);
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
  let renderer: WebGLRenderer | undefined;
  let ground: ReturnType<typeof terrainLayer> | undefined;
  let buildings: ReturnType<typeof landmarkLayer> | undefined;
  function remove(id: string) {
    const entry = models.get(id);
    if (!entry) return;
    delete entry.pin.dataset.support;
    delete entry.pin.dataset.busModel;
    delete entry.pin.dataset.busVariant;
    delete entry.pin.dataset.busNumber;
    entry.pin.style.removeProperty("--bus-lift");
    scene.remove(entry.model);
    models.delete(id);
    if (![...models.values()].some((m) => m.key === entry.key))
      releasePaint(entry.key);
  }
  function dispose() {
    ground?.dispose();
    ground = undefined;
    buildings?.dispose();
    buildings = undefined;
    for (const id of models.keys()) remove(id);
    for (const key of paints.keys()) releasePaint(key);
    const resources = new Set<{ dispose(): void }>();
    for (const template of templates.values())
      template.traverse((m) => {
        if (m instanceof Mesh) {
          resources.add(m.geometry);
          resources.add(m.material);
        }
      });
    for (const resource of resources) resource.dispose();
    templates.clear();
    shadow?.geometry.dispose();
    shadow?.material.map?.dispose();
    shadow?.material.dispose();
    shadow = undefined;
    renderer?.dispose();
    renderer = undefined;
  }
  let map: GLMap;
  function project(matrix: ArrayLike<number>) {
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
    camera.projectionMatrix.fromArray(matrix).multiply(local);
    camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();

    return { origin, unit };
  }
  const groundLayer: CustomLayerInterface = {
    id: "rulive-ground",
    type: "custom",
    renderingMode: "3d",
    onAdd(m) {
      if (renderer) ground = terrainLayer(m, dark);
    },
    onRemove() {
      ground?.dispose();
      ground = undefined;
    },
    render(gl, options) {
      if (!renderer || !ground || gl.isContextLost()) return;
      try {
        const { origin, unit } = project(
          options.defaultProjectionData.mainMatrix,
        );
        let bus;
        for (const [id, entry] of models) {
          const pin = fleet.get(id);
          if (!pin?.selected || !pin.modelEligible) continue;
          const pose = roadPose(pin.motion, pin.frameTime);
          if (!pose) continue;
          const at = MercatorCoordinate.fromLngLat(pin.marker.getLngLat());
          bus = {
            x: (at.x - origin.x) / unit,
            z: (at.y - origin.y) / unit,
            bearing: pose.bearing,
            length: entry.model.userData.length,
          };
          break;
        }
        ground.draw(
          renderer,
          camera,
          origin,
          unit,
          buildings?.ready() ? buildings.shadows : undefined,
          bus,
        );
      } catch {
        ground.dispose();
        ground = undefined;
        renderer.resetState();
      }
    },
  };
  const vehicles: CustomLayerInterface = {
    id: "bus-vehicles",
    type: "custom",
    renderingMode: "3d",
    onAdd(m, gl) {
      map = m;
      try {
        renderer = new WebGLRenderer({ canvas: m.getCanvas(), context: gl });
        renderer.autoClear = false;
        buildings = landmarkLayer(m, scene, dark);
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
            zoom < entryZoom ||
            !target?.modelEligible ||
            target.paintKey !== entry.key ||
            target.marker.getElement() !== entry.pin
          )
            remove(id);
        }
        if (zoom < entryZoom) {
          buildings?.unload();
          return;
        }
        const { origin, unit } = project(
          options.defaultProjectionData.mainMatrix,
        );
        const canvas = map.getCanvas();
        const frame = ground?.frame();
        let subject: Group | undefined;
        for (const [id, bus] of fleet) {
          const { marker, motion, frameTime, modelEligible } = bus;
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
            // Bound atlas memory in a crowd. Extra pins remain selectable.
            if (!bus.selected && models.size >= 12) continue;
            entry = {
              model: createModel(bus),
              pin: marker.getElement(),
              key: bus.paintKey,
            };
            models.set(id, entry);
            scene.add(entry.model);
            entry.pin.dataset.busModel = entry.model.userData.display;
            entry.pin.dataset.busVariant = entry.model.userData.variant;
            if (bus.number)
              entry.pin.dataset.busNumber = entry.model.userData.reference;
          }
          const { model, pin } = entry;
          if (bus.selected) subject = model;
          const at = MercatorCoordinate.fromLngLat(ll);
          const scale = at.meterInMercatorCoordinateUnits() / unit;
          model.position.set(
            (at.x - origin.x) / unit,
            0,
            (at.y - origin.y) / unit,
          );
          model.scale.setScalar(scale);
          let pitch = 0,
            roll = 0,
            mode = "flat";
          if (frame) {
            const x = frame.x + model.position.x / frame.scale;
            const z = frame.z + model.position.z / frame.scale;
            const weight = groundWeight(frame, x, z);
            const contact =
              weight > 0 &&
              roadSupport(
                frame.terrain.road,
                x,
                z,
                pose.bearing,
                model.userData.frontAxle,
                model.userData.rearAxle,
              );
            if (contact) {
              mode = contact.both ? "axles" : "pavement";
              model.position.y =
                (contact.height - frame.level) * frame.scale * weight;
              pitch = contact.pitch * weight;
              roll = contact.roll * weight;
            }
          }
          model.getObjectByName("road-contact")!.visible =
            !bus.selected || mode === "flat";
          if (pin.dataset.support !== mode) pin.dataset.support = mode;
          model.rotation.set(pitch, -pose.bearing, roll, "YXZ");
          for (const wheel of model.children) {
            if (wheel.name.startsWith("Front") || wheel.name.startsWith("Rear"))
              wheel.rotation.x = -pose.meters / 0.502;
          }
          const lift = -Math.ceil(6.8 * unit * scale * 512 * 2 ** zoom);
          if (pin.style.getPropertyValue("--bus-lift") !== lift + "px")
            pin.style.setProperty("--bus-lift", lift + "px");
        }
        try {
          const campus = buildings?.update(
            camera,
            origin,
            unit,
            subject,
            frame,
          );
          if (!models.size && !campus) return;
          renderer.resetState();
          renderer.render(scene, camera);
        } catch {
          // A failed optional overlay must not remove the vehicle layer.
          buildings?.dispose();
          buildings = undefined;
          renderer.resetState();
          renderer.render(scene, camera);
        }
      } catch {
        dispose();
      }
    },
  };
  return { groundLayer, vehicles };
}
