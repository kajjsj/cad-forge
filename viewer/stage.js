// Shared Three.js stage: one scene contract for the browser viewer and the
// headless photo booth. Realism stack: PBR materials from the glTF,
// HDRI-style environment lighting (PMREM), ACES filmic tone mapping,
// PCF soft shadows, and SSAO post-processing.
import * as THREE from './vendor/three.module.js';
import { GLTFLoader } from './vendor/jsm/loaders/GLTFLoader.js';
import { RoomEnvironment } from './vendor/jsm/environments/RoomEnvironment.js';
import { EffectComposer } from './vendor/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from './vendor/jsm/postprocessing/RenderPass.js';
import { SSAOPass } from './vendor/jsm/postprocessing/SSAOPass.js';
import { OutputPass } from './vendor/jsm/postprocessing/OutputPass.js';

const TONE_MAPPING = {
  aces: THREE.ACESFilmicToneMapping,
  neutral: THREE.NeutralToneMapping,
  none: THREE.NoToneMapping,
};

function fitShadowCamera(light, box) {
  const sphere = box.getBoundingSphere(new THREE.Sphere());
  const cam = light.shadow.camera;
  const r = Math.max(sphere.radius, 1);
  cam.left = -r; cam.right = r; cam.top = r; cam.bottom = -r;
  cam.near = 0.1; cam.far = r * 6;
  light.shadow.mapSize.set(2048, 2048);
  light.shadow.bias = -0.0004;
  light.shadow.normalBias = 0.02;
  cam.updateProjectionMatrix();
}

export function createStage(canvas, sceneDesc) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
  renderer.setSize(canvas.clientWidth || canvas.width, canvas.clientHeight || canvas.height, false);
  renderer.setPixelRatio(1);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = TONE_MAPPING[sceneDesc.tone_mapping] ?? THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = sceneDesc.exposure ?? 1.0;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(sceneDesc.background || '#cfe4f0');

  const camera = new THREE.PerspectiveCamera(
    sceneDesc.camera.fov_deg ?? 45,
    canvas.width / canvas.height, sceneDesc.camera.near ?? 0.1, sceneDesc.camera.far ?? 500
  );

  const pmrem = new THREE.PMREMGenerator(renderer);
  const envTex = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environment = envTex;

  const sun = new THREE.DirectionalLight(
    new THREE.Color(sceneDesc.sun?.color || '#fff4e0'),
    sceneDesc.sun?.intensity ?? 3.0
  );
  const dir = new THREE.Vector3(...(sceneDesc.sun?.direction || [-0.5, -0.6, -0.5])).normalize();
  sun.position.copy(dir.multiplyScalar(-40));
  sun.castShadow = sceneDesc.sun?.cast_shadows !== false;
  scene.add(sun);
  scene.add(new THREE.HemisphereLight(0xbfd8ee, 0x8a7d6a, 0.35));

  const stage = { renderer, scene, camera, sun, envTex, pmrem, model: null, composer: null, ground: null };

  stage.applyEnvIntensity = (k) => {
    stage.model?.traverse((o) => {
      if (o.isMesh && o.material) {
        for (const m of Array.isArray(o.material) ? o.material : [o.material]) m.envMapIntensity = k;
      }
    });
  };

  stage.loadModel = (url) => new Promise((resolve, reject) => {
    new GLTFLoader().load(url, (gltf) => {
      if (stage.model) scene.remove(stage.model);
      if (stage.ground) { scene.remove(stage.ground); stage.ground = null; }
      stage.model = gltf.scene;
      scene.add(stage.model);

      const box = new THREE.Box3().setFromObject(stage.model);
      const center = box.getCenter(new THREE.Vector3());
      const size = box.getSize(new THREE.Vector3());
      const radius = box.getBoundingSphere(new THREE.Sphere()).radius;

      stage.applyEnvIntensity(sceneDesc.env_intensity ?? 0.9);
      stage.model.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });

      sun.position.copy(center).add(dir.clone().multiplyScalar(-radius * 4));
      sun.target.position.copy(center);
      scene.add(sun.target);
      fitShadowCamera(sun, box);

      if (sceneDesc.ground_shadow !== false) {
        const ground = new THREE.Mesh(
          new THREE.PlaneGeometry(radius * 12, radius * 12),
          new THREE.ShadowMaterial({ opacity: 0.32 })
        );
        ground.rotation.x = -Math.PI / 2;
        ground.position.set(center.x, box.min.y - 0.005, center.z);
        ground.receiveShadow = true;
        scene.add(ground);
        stage.ground = ground;
      }

      const pos = new THREE.Vector3(...(sceneDesc.camera.position || [radius * 2, radius, radius * 2]));
      camera.position.copy(sceneDesc.camera.__relative ? pos.add(center) : pos);
      camera.near = Math.max(radius / 100, 0.05);
      camera.far = radius * 30;
      camera.updateProjectionMatrix();
      stage.frameCamera = () => {
        camera.lookAt(new THREE.Vector3(...(sceneDesc.camera.target || [center.x, center.y, center.z])));
      };
      stage.frameCamera();

      if (sceneDesc.ssao !== false) {
        const composer = new EffectComposer(renderer);
        composer.addPass(new RenderPass(scene, camera));
        const ssao = new SSAOPass(scene, camera, canvas.width, canvas.height);
        ssao.kernelRadius = radius * 0.35;
        ssao.minDistance = 0.0008;
        ssao.maxDistance = 0.08;
        composer.addPass(ssao);
        composer.addPass(new OutputPass());
        stage.composer = composer;
      }
      resolve(stage);
    }, undefined, reject);
  });

  stage.render = () => {
    if (stage.composer) stage.composer.render();
    else renderer.render(scene, camera);
  };

  stage.dispose = () => {
    stage.pmrem.dispose();
    renderer.dispose();
  };

  return stage;
}
