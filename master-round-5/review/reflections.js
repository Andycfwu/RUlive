import * as THREE from "three";

// Each mirror is shared by the parallel panes along one elevation. Smaller
// returns and distant windows still follow the camera and reflect the sky.
const vertexShader = `
  varying vec3 world;
  void main(){
    vec4 p = modelMatrix * vec4(position, 1.);
    world = p.xyz;
    gl_Position = projectionMatrix * viewMatrix * p;
  }`;
const fragmentShader = `
  varying vec3 world;
  uniform sampler2D mirror0, mirror1;
  uniform mat4 project0, project1;
  uniform vec4 wall0, wall1;
  uniform float strength;
  uniform vec3 tint;
  uniform bool activeGlass;
  vec3 sky(vec3 ray) {
    vec3 cloud = vec3(.762,.876,.996);
    vec3 blue = vec3(.13,.356,.67);
    vec3 horizon = mix(vec3(.202,.225,.206),cloud,smoothstep(-.2,.04,ray.y));
    return mix(horizon,blue,smoothstep(.01,.37,ray.y));
  }
  float matchPlane(vec4 plane, vec3 n) {
    float dist = abs(dot(plane,vec4(world,1.)));
    return step(.996,dot(plane.xyz,n)) * (1. - smoothstep(1.,2.,dist));
  }
  vec4 sampleSite(sampler2D site, mat4 projection) {
    vec4 p = projection * vec4(world,1.);
    vec2 uv = .5 + .5*p.xy/p.w;
    vec2 edge = smoothstep(vec2(0.), vec2(.035), min(uv,1.-uv));
    return texture2D(site,uv) * (edge.x*edge.y*step(.01,p.w));
  }
  void main() {
    // Welded corners share vertices, so use the actual plane normal here.
    vec3 n = normalize(cross(dFdx(world),dFdy(world)));
    vec3 eye = normalize(cameraPosition-world);
    vec3 ray = reflect(-eye,n);
    vec3 light = sky(ray);
    vec4 site = vec4(0.);
    float a = matchPlane(wall0,n);
    float b = matchPlane(wall1,n);
    if (a > .0) site = sampleSite(mirror0,project0)*a;
    else if (b > .0) site = sampleSite(mirror1,project1)*b;
    vec3 reflection = mix(light,site.rgb,site.a);
    float grazing = pow(1.-clamp(dot(eye,n),.0,1.), 4.);
    float r = activeGlass ? mix(strength,.86,grazing) : .0;
    float opacity = mix(.115,1.,r);
    gl_FragColor = vec4(mix(tint,reflection,r/opacity),opacity);
    #include <colorspace_fragment>
  }`;

// A low-resolution linear radiance field for the brushed metal only.
// Three prefilters it once based on roughness, independently of the glass.
function metalLight() {
  const width = 128,
    height = 64;
  const data = new Uint8Array(width * height * 4);
  const pavement = new THREE.Color(0xd1c8ba),
    zenith = new THREE.Color(0xb1cafa);
  const color = new THREE.Color(),
    horizon = new THREE.Color(1, 0.986, 0.939);
  for (let j = 0; j < height; j++) {
    const y = Math.sin(Math.PI * ((j + 0.5) / height - 0.5));
    for (let i = 0; i < width; i++) {
      const azimuth = (i / width) * Math.PI * 2;
      const light = THREE.MathUtils.smoothstep(y, -0.16, 0.15);
      const variation = 0.86 + 0.115 * Math.sin(azimuth * 3 + 0.21) + 0.065 * Math.sin(azimuth * 9);
      color
        .copy(pavement)
        .multiplyScalar(0.69)
        .lerp(zenith, light)
        .lerp(horizon, Math.exp(-y * y * 7) * 0.73);
      const k = 4 * (width * j + i);
      data[k] = 255 * color.r * variation;
      data[k + 1] = 255 * color.g * variation;
      data[k + 2] = 255 * color.b * variation;
      data[k + 3] = 255;
    }
  }
  const texture = new THREE.DataTexture(data, width, height);
  texture.mapping = THREE.EquirectangularReflectionMapping;
  texture.needsUpdate = true;
  return texture;
}

export function glazing(renderer, model, streetPoint) {
  const proxy = new THREE.Scene();
  const eye = new THREE.PerspectiveCamera();
  const point = streetPoint(0, 0, 35);
  const U = streetPoint(1, 0, 35).sub(point);
  const V = streetPoint(0, 1, 35).sub(point);
  function elevation(x, y, n) {
    return new THREE.Plane().setFromNormalAndCoplanarPoint(n, streetPoint(x, y, 35));
  }
  const street = elevation(0, -4.8, V.clone().negate());
  const garden = elevation(50.7, 0, U);
  const court = elevation(38.8, 0, U.clone().negate());
  const rear = elevation(0, 9.85, V);
  // Skip an entire mirror pass if its windows are out of view.
  const bounds = new Map();
  for (const [plane, x1, y1, x2, y2] of [
    [street, -52, -6, 51, -4],
    [garden, 49, -5, 53, 54],
    [court, 37, 10, 40, 54],
    [rear, -31, 9, 39, 11],
  ]) {
    const box = new THREE.Box3();
    for (const u of [x1, x2])
      for (const v of [y1, y2]) for (const z of [35, 62]) box.expandByPoint(streetPoint(u, v, z));
    bounds.set(plane, box);
  }
  const frustum = new THREE.Frustum();
  const view = new THREE.Matrix4();
  const uniforms = { activeGlass: { value: true } };
  const mirrors = [0, 1].map((i) => {
    const target = new THREE.WebGLRenderTarget(768, 480);
    const projection = new THREE.Matrix4();
    const plane = new THREE.Vector4();
    uniforms["mirror" + i] = { value: target.texture };
    uniforms["project" + i] = { value: projection };
    uniforms["wall" + i] = { value: plane };
    return { target, projection, plane };
  });
  const metal = metalLight();
  const glass = new Map();
  const surfaces = new Map();
  const layers = [];
  model.updateMatrixWorld(true);
  model.traverse((o) => {
    if (!o.isMesh) return;
    const source = o.userData.layer ? o : o.parent;
    const layer = source.userData.layer;
    const { name, color } = o.material;
    if (["B_Cap", "B_Silver", "B_Spandrel"].includes(name)) {
      o.material.envMap = metal;
      o.material.envMapIntensity = 1.26;
    }
    if (
      name.startsWith("B_") &&
      o.material.emissiveIntensity &&
      !["B_Warm", "B_Lamp", "B_Plaster"].includes(name)
    ) {
      o.material.emissiveIntensity = 0.08;
    }
    const isGlass = name === "B_ResidentialGlass" || name === "B_ShopGlass";
    if (isGlass) {
      if (!glass.has(name)) {
        glass.set(
          name,
          new THREE.ShaderMaterial({
            name,
            vertexShader,
            fragmentShader,
            transparent: true,
            depthWrite: false,
            uniforms: {
              ...uniforms,
              strength: { value: name === "B_ResidentialGlass" ? 0.321 : 0.168 },
              tint: { value: color },
            },
          }),
        );
      }
      o.material = glass.get(name);
      o.castShadow = o.receiveShadow = false;
    }
    if (layer === "Footprints" || (layer === "Facade B" && !isGlass)) return;
    // Reuse the model's buffers and clipping planes. The reflected scene has
    // no texture reads, shadow pass, transparent sorting or recursive mirrors.
    if (!surfaces.has(name)) {
      const base =
        name === "B_BuffBrick"
          ? new THREE.Color(0xd7cfc1)
          : name === "B_PatinaCopper"
            ? new THREE.Color(0x87a3a5)
            : color.clone();
      surfaces.set(
        name,
        new THREE.MeshBasicMaterial({ color: base.multiplyScalar(0.69), side: THREE.DoubleSide }),
      );
    }
    const mesh = new THREE.Mesh(o.geometry, surfaces.get(name));
    mesh.matrixAutoUpdate = false;
    mesh.matrix.copy(o.matrixWorld);
    proxy.add(mesh);
    layers.push({ mesh, source });
  });

  const offset = new THREE.Vector3(),
    direction = new THREE.Vector3();
  const clear = new THREE.Color();
  function renderMirror(mirror, plane, camera, moving) {
    const { target, projection } = mirror;
    // The long axis follows the viewport. Use smaller mirror buffers during movement.
    const scale=moving ? .5 : 1;
    if (camera.aspect < 1) target.setSize(384*scale, 640*scale);
    else target.setSize(768*scale, 480*scale);
    const n = plane.normal;
    mirror.plane.set(n.x, n.y, n.z, plane.constant);
    eye.position
      .copy(camera.position)
      .addScaledVector(n, -2 * plane.distanceToPoint(camera.position));
    eye.up.setFromMatrixColumn(camera.matrixWorld, 1).reflect(n);
    eye.lookAt(camera.getWorldDirection(direction).reflect(n).add(eye.position));
    eye.projectionMatrix.copy(camera.projectionMatrix);
    eye.updateMatrixWorld();
    projection.multiplyMatrices(eye.projectionMatrix, eye.matrixWorldInverse);
    const clip = plane.clone();
    clip.constant -= 1.2;
    renderer.clippingPlanes = [clip];
    renderer.setRenderTarget(target);
    renderer.render(proxy, eye);
  }

  return function update(camera, enabled, moving) {
    uniforms.activeGlass.value = enabled;
    for (const mirror of mirrors) mirror.plane.set(0, 0, 0, 0);
    if (!enabled || camera.isOrthographicCamera) return;
    camera.updateMatrixWorld();
    offset.copy(camera.position).sub(point);
    const x = offset.dot(U),
      y = offset.dot(V);
    if (x < -100 || x > 146 || y > 123 || y < -105 || offset.y > 79) return;
    const planes = [];
    if (y < -4.75) planes.push(street);
    else if (y > 9.85 && x < 50.7) planes.push(rear);
    if (x > 50.7) planes.push(garden);
    else if (x < 38.8 && y > 9.85) planes.push(court);
    frustum.setFromProjectionMatrix(
      view.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse),
    );
    const visible = planes.filter((p) => frustum.intersectsBox(bounds.get(p)));
    if (!visible.length) return;
    for (const { mesh, source } of layers) mesh.visible = source.visible && source.parent.visible;
    const alpha = renderer.getClearAlpha(),
      clips = renderer.clippingPlanes;
    renderer.getClearColor(clear);
    renderer.setClearColor(0, 0);
    try {
      visible.forEach((plane, i) => renderMirror(mirrors[i], plane, camera, moving));
    } finally {
      renderer.setRenderTarget(null);
      renderer.clippingPlanes = clips;
      renderer.setClearColor(clear, alpha);
    }
  };
}
